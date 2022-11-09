import discord
import requests
import json
import random
import traceback
from typing import List, Any
from discord import app_commands, Interaction
from discord.ext import commands
from bs4 import BeautifulSoup

TEST_GUILD = discord.Object(667808218910556161)


# 전투정보실 검색해서 결과 보내주는 함수, 리턴값은 딕셔너리. 하나라도 없으면 바로 팅겨버리는 매직이 일어날 것.
def loa_searcher(character_id: str):
    hdr = {'Accept-Language': 'ko_KR,en;q=0.8', 'User-Agent': 'Mozilla/5.0'}
    url = 'https://lostark.game.onstove.com/Profile/Character/' + character_id
    req = requests.get(url, headers=hdr)
    html = req.text
    soup = BeautifulSoup(html, 'html.parser')

    output = {'name': character_id,
              'server': soup.find('span', class_='profile-character-info__server').get_text()[1:]}

    # 서버와 길드*
    try:
        output['guild'] = soup.find('div', class_='game-info__guild').find_all('span')[1].get_text()
    except:
        output['guild'] = '-'

    # 직업
    try:
        output['job'] = soup.find('img', class_='profile-character-info__img').attrs['alt']
        output['jobicon'] = soup.find('img', class_='profile-character-info__img').attrs['src']
    except:
        output['job'] = "알 수 없는 직업"

    # 아바타
    output['avatar'] = soup.find('div', class_="profile-equipment__character").find('img').attrs['src']

    # 레벨들
    output['itemlv'] = soup.find('div', class_='level-info2__expedition').find_all('span')[1].get_text()
    output['expedlv'] = soup.find('div', class_='level-info__expedition').find_all('span')[1].get_text()
    output['charlv'] = soup.find('div', class_='level-info__item').find_all('span')[1].get_text()

    # 기본 특성 (공격력, 체력)
    temp = soup.find('div', class_='profile-ability-basic').find_all('span')
    output['atk'] = temp[1].get_text()
    output['def'] = temp[3].get_text()

    # 전투 특성
    temp = soup.find('div', class_='profile-ability-battle').find_all('span')
    output['치명'] = temp[1].get_text()
    output['특화'] = temp[3].get_text()
    output['제압'] = temp[5].get_text()
    output['신속'] = temp[7].get_text()
    output['인내'] = temp[9].get_text()
    output['숙련'] = temp[11].get_text()

    # 각인
    temp = soup.find('div', class_='profile-ability-engrave').find_all('span')
    eng_temp = ''
    if not temp:
        eng_temp += '활성화된 각인 없음'
    else:
        for i in temp:
            eng_temp += str(i.get_text())
            eng_temp += '\n'
    output['engraves'] = eng_temp

    # 장비
    # 데이터 들어있는 json은 코드의 script에 들어있음.
    # 첫 줄과 두번째 줄은 공백이므로 제거하고, 3번째줄의 14번째 글자까지는 '$.script = '이 부분이라서 제거, 마지막 줄의 공백과 ;도 제거
    char_data_raw = soup.find('script', type="text/javascript").text[2:][14:]
    char_data_raw = char_data_raw[:-2][:-1]

    char_data_raw_json = json.loads(char_data_raw)

    # 장비 id 리스트 가져오기. 장비 비어있으면 오류 생길 거 같은데? 비어있으면 False 반환
    char_equip_id_list = []
    for i in range(1, 7):  # 0~5는 장비 6~14는 장신구
        try:
            char_equip_id_list.append(soup.find("div", class_=f"slot{i}").attrs["data-item"])
        except:
            char_equip_id_list.append(False)

    output['equipment'] = ""
    for i in char_equip_id_list:
        if i:
            temp = char_data_raw_json['Equip'][i]["Element_000"]["value"][40:]  # 앞의 html 태그 제거
            temp = temp[:-11]  # 뒤의 html 태그 제거
        else:
            temp = ' - '
        temp += '\n'
        output['equipment'] += temp
    output['equipment'] = output['equipment'][:-1]

    return output


# 검색 결과 보여주기 위한 임베드 틀
class LoaSearchEmbed(discord.Embed):
    def __init__(self, data: dict):
        super(LoaSearchEmbed, self).__init__(title=data['itemlv'],
                                             description=f"`원정대레벨`: {data['expedlv']}\n`전투레벨`: {data['charlv']}")
        self.avatar_url = data['avatar']  # 아바타는 나중에 버튼 눌렀을 때 추가하기 위해서 따로 저장만 해둠
        self.set_author(name=data['name'] + ' - ' + data['job'],
                        url='https://lostark.game.onstove.com/Profile/Character/'+data['name'],
                        icon_url=data['jobicon'])
        self.add_field(name='소속',
                       value='`서버`: ' + data['server'] + '\n`길드`: ' + data['guild'],
                       inline=True)
        self.add_field(name='기본 특성',
                       value='`공격력`: ' + data['atk'] + '\n`생명력`: ' + data['def'],
                       inline=True)

        # 100 이하의 특성은 버림
        temp = ""  # 출력 문자열 만들기 위한 임시 변수
        for i in ['치명', '특화', '신속', '제압', '인내', '숙련']:
            if int(data[i]) >= 100:
                temp += f"`{i}` {data[i]} "

        self.add_field(name='전투 특성',
                       value=temp,
                       inline=True)
        self.add_field(name='각인 효과',
                       value=f"```{data['engraves']}```", inline=True)
        self.add_field(name='장비',
                       value=f"```{data['equipment']}```", inline=True)

    def avatar_add(self):  # 임베드에 캐릭터 모습을 추가하는 함수
        self.set_image(url=self.avatar_url)


class StoneSimulator:
    """
    돌 세공하는 시뮬레이터 클래스
    """
    def __init__(self):
        self.ps = [75, 65, 55, 45, 35, 25]  # 확률 한 칸씩 이동하면서 증가/감소
        self.total_attempts = 0             # 전체 시행 횟수, 30회가 기준
        self.engravings = [[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],  # 각인 세 개의 각 성공 여부를 저장 2=성공, 3=실패
                           [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                           [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]]
        self.engrave_success = [0, 0, 0]    # 각인별로 성공 횟수 저장. 위 리스트와 합치려고 했는데 이미 만든 후라 귀찮아서 그냥 따로 만듦
        self.e_attempts = [0, 0, 0]         # 각인별로 시도 횟수 저장. 각인이 어디까지 세공되었는지 저장하는 용도. (위 리스트의 인덱스용)
        self.pass_streak = 0                # 성공 확률 이동 위한 인덱스

    def lottery(self, possibility: int) -> bool:  # 성공 여부 판단 위한 함수. 1~100까지 숫자 중 하나 뽑고, 확률보다 낮으면 성공 높으면 실패.
        """
        성공 여부 판단하기 위한 함수

        :param possibility: 성공 확률
        :return: 성공 여부 (True = 성공, False = 실패)
        """
        a = random.randint(1, 100)
        if a <= possibility:
            return True   # 성공하면 참 반환
        else:
            return False  # 실패하면 거짓 반환

    def stone_process(self, engrave_num) -> int:
        """
        세공 진행하는 함수

        :param engrave_num: 어떤 각인인지
        :return: 0 = 각인 횟수 초과, 1 = 성공, 2 = 실패
        """
        if self.engravings[engrave_num][self.e_attempts[engrave_num]]:  # 만약 모든 세공이 진행되어서 engraving에서 1이 반환되면 그냥 끝냄.
            return 0

        ps_now = self.ps[self.pass_streak]  # 각인이 끝난게 아니라면 현재 확률을 저장해둠
        pass_fail = self.lottery(ps_now)    # 현재 확률을 전달해서 성공 여부를 저장

        if pass_fail:
            self.engravings[engrave_num][self.e_attempts[engrave_num]] = 2  # 성공했다면 각인 리스트에 2 저장
            self.e_attempts[engrave_num] += 1                               # 저장 한 다음 시도 횟수 1회 추가
            return 1                                                        # (먼저 추가하면 끝난 각인에다가 버튼 눌러도 횟수 늘어남)

        else:
            self.engravings[engrave_num][self.e_attempts[engrave_num]] = 3  # 실패하면 각인 리스트에 3 저장
            self.e_attempts[engrave_num] += 1                               # 시도 횟수 추가
            return 2

    def stone_engraving(self, user_input: int) -> bool:     # 각인 진행 하는 함수
        if self.total_attempts < 30:                        # 총 세공 횟수 30회 이하라면 진행함
            temp = self.stone_process(user_input)           # 임시에 세공 함수 결과 넣어둠 (1, 2, 3)
            if temp == 1:                                   # 1 = 성공
                self.pass_streak += 1                       # 확률 오른쪽으로 한 칸 이동
                self.engrave_success[user_input] += 1       # 성공 횟수 1회 추가
                if self.pass_streak > 5:                    # 5번 이상 연속 성공시 더 이동할 곳이 없으므로 5로 조정
                    self.pass_streak = 5
                self.total_attempts += 1                    # 총 시도 횟수 1회 추가
            elif temp == 2:                                 # 2 = 실패
                self.pass_streak -= 1                       # 확룰 왼쪽으로 한 칸 이동
                if self.pass_streak < 0:                    # 너무 많이 실패했으면 더 이동할 곳 없으므로 0으로 조정
                    self.pass_streak = 0
                self.total_attempts += 1
            elif temp == 0:                  # 0은 각인이 끝난 상태라는 것. 처음에 시험삼아 짤 때의 흔적 중 하나
                pass
            return True                      # 각인 성공 했으면 참 반환
        else:
            return False                     # 각인 실패 (시도 횟수 30회 이상) 했으면 거짓 반환


class LoaCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="로아", description="로스트아크 전투정보실 정보를 가져옵니다.")
    @app_commands.describe(character_id="검색할 캐릭터의 이름을 입력하세요.")
    async def loa_search(self, interaction: Interaction, character_id: str):
        class LoaSearchView(discord.ui.View):
            def __init__(self):
                super(LoaSearchView, self).__init__(timeout=60)
                self.embed = LoaSearchEmbed(loa_searcher(character_id))
                self.response = None
                self.add_item(discord.ui.Button(style=discord.ButtonStyle.url,
                                   label='전투정보실',
                                   url='https://lostark.game.onstove.com/Profile/Character/' + character_id))
                self.add_item(discord.ui.Button(style=discord.ButtonStyle.url,
                                   label='로아와',
                                   url='https://loawa.com/char/' + character_id))

            @discord.ui.button(label="캐릭터 사진 펼치기", style=discord.ButtonStyle.blurple)
            async def avatar_button(self, interaction: Interaction, button: discord.ui.Button):
                button.style = discord.ButtonStyle.grey
                button.disabled = True
                self.embed.avatar_add()
                await interaction.response.edit_message(embed=self.embed, view=self)

            async def on_timeout(self) -> None:
                self.avatar_button.disabled = True
                await self.response.edit(embed=self.embed, view=self)

        view = LoaSearchView()
        await interaction.response.send_message(view=view, embed=view.embed)
        view.response = await interaction.original_response()
        await view.wait()

        return

    @app_commands.command(name="세공", description="로스트아크 어빌리티스톤 세공 시뮬레이터입니다.")
    async def loa_stone_simulator(self, interaction: Interaction):
        # 메세지로 보낼 임베드 틀
        class StoneEmbed(discord.Embed):
            def __init__(self):  # 세공전: ◊ 세공실패: 🔸 세공성공: 🔹
                super(StoneEmbed, self).__init__(title="세공 시뮬레이터",
                                                 description="현재 성공 확률 `75%`")
                self.add_field(name="각인1",
                               value="◻◻◻◻◻◻◻◻◻◻ (성공 0회)",
                               inline=False)
                self.add_field(name="각인2",
                               value="◻◻◻◻◻◻◻◻◻◻ (성공 0회)",
                               inline=False)
                self.add_field(name="디버프",
                               value="◻◻◻◻◻◻◻◻◻◻ (성공 0회)",
                               inline=False)

            def embed_update(self, engraving: list, possibility: int, engrave_success: list) -> None:
                """
                임베드 내용을 각인 결과에 따라 최신화 하는 함수.

                :param engraving: 전체 각인 담은 리스트 (시뮬레이터 클래스의 engraving 리스트와 같은 것)
                :param possibility: 현재 성공 확률 (시뮬레이터 클래스의 ps[pass_streak] 변수와 같음)
                :param engrave_success: 각인별 성공 횟수 (시뮬레이터 클래스의 engrave_success 변수와 같음)
                :return: None
                """
                self.description = f"현재 성공 확률 `{possibility}%`"
                self.clear_fields()  # 다 날리고 다시 작성

                def drawer(engrave_list):   # 피라미드를 그리세요 [1점]
                    temp = ""               # 각인 결과 그린 문자열 저장할 변수
                    for i in engrave_list:  # 각인 리스트에 저장되어있는 값에 따라서 도형 그리기
                        if i == 0:
                            temp += "◻"
                        if i == 2:
                            temp += "🔹"
                        if i == 3:
                            temp += "🔸"
                    return temp

                for i, j in enumerate(engraving):  # 각인 1부터 차례대로 그림, 어떤 각인인지는 인덱스로 판단
                    if i == 0:
                        self.add_field(name="각인1", value=f"{drawer(j)} (성공 {engrave_success[0]}회)", inline=False)
                    if i == 1:
                        self.add_field(name="각인2", value=f"{drawer(j)} (성공 {engrave_success[1]}회)", inline=False)
                    if i == 2:
                        self.add_field(name="디버프", value=f"{drawer(j)} (성공 {engrave_success[2]}회)", inline=False)

            def on_eng_finish(self, engrave_success: list):
                self.description = f"`세공 종료!`"
                self.add_field(name="세공 결과", value=f"{engrave_success[0]}/{engrave_success[1]} 돌 (디버프 {engrave_success[2]})")

        class StoneButton(discord.ui.Button['StoneView']):
            def __init__(self, number, name):
                super(StoneButton, self).__init__(label=name, style=discord.ButtonStyle.blurple)
                self.eng_num = number  # 각인 버튼 눌렸을 때 어떤 버튼인지 확인하기 위해서 넣어둠

            async def callback(self, interaction: Interaction) -> Any:
                """
                각인 버튼 눌렸을 때 실행되는 함수
                """
                assert self.view is not None
                view: StoneView = self.view
                if interaction.user.id != view.stone_owner:  # 버튼 누른 사람이 처음 실행한 사람이 아니라면
                    await interaction.response.send_message("명령어를 실행한 사람만 세공이 가능합니다.\n직접해보기: /세공", ephemeral=True)
                    return
                else:
                    view.simulator.stone_engraving(self.eng_num)
                    view.embed.embed_update(view.simulator.engravings,                      # 각인 결과 리스트 전달
                                            view.simulator.ps[view.simulator.pass_streak],  # 현재 성공 확률 전달
                                            view.simulator.engrave_success)                 # 각인 결과 전달

                    # 세공 누른 횟수가 30회를 넘었다면
                    if view.simulator.total_attempts >= 30:
                        view.embed.on_eng_finish(view.simulator.engrave_success)  # 임베드에서 각인 종료 함수 실행
                        for child in view.children:                               # 모든 버튼 비활성화
                            child.disabled = True
                            child.style = discord.ButtonStyle.grey
                    await view.response.edit(view=view, embed=view.embed)       # 바뀐 내용으로 메세지 최신화
                    await interaction.response.defer()                          # 상호작용 실패! 가 안 뜨게 하려면 넣어야

            async def on_error(self, interaction: Interaction, error: Exception) -> None:
                await interaction.response.send_message(f"오류 발생\n```{type(error).__name__} - {error}```")
                traceback.print_tb(error.__traceback__)

        class StoneView(discord.ui.View):
            children: List[StoneButton]

            def __init__(self, stone_owner: int):
                super(StoneView, self).__init__(timeout=120)
                self.response = None                # 오리지널 리스폰스 넣어둘 곳 (수정할 때 필요)
                self.simulator = StoneSimulator()   # 시뮬레이터 불러오기
                self.embed = StoneEmbed()           # 임베드 만들어두기
                self.stone_owner = stone_owner      # 처음 기능 실행한 사람 누군지 저장해두기
                for i, j in enumerate(["각인1", "각인2", "디버프"]):  # 버튼 세 개 만드는데, 각인 012로 버튼 구별함.
                    self.add_item(StoneButton(i, j))

            async def on_timeout(self) -> None:  # 타임아웃되면 버튼 다 비활성화 해버리기
                for child in self.children:
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey
                await self.response.edit(view=self, embed=self.embed)

            async def on_error(self, interaction: Interaction, error: Exception, item) -> None:
                await interaction.response.send_message(
                    f"Error occurred at {item}\n```{type(error).__name__} - {error}```")
                traceback.print_tb(error.__traceback__)

        view = StoneView(interaction.user.id)
        await interaction.response.send_message(view=view, embed=view.embed)
        view.response = await interaction.original_response()


# Function to add cogs to bot command tree
async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(LoaCommands(bot))

