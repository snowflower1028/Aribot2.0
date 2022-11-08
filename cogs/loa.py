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
        self.avatar_url = data['avatar']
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
        temp = ""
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

    def avatar_add(self):
        self.set_image(url=self.avatar_url)


# 돌 세공 시뮬레이터
class StoneSimulator:
    def __init__(self):
        self.ps = [75, 65, 55, 45, 35, 25]
        self.total_attempts = 0
        self.engravings = [[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]]
        self.engrave_success = [0, 0, 0]
        self.e_attempts = [0, 0, 0]
        self.pass_streak = 0

    def lottery(self, possibility):
        a = random.randint(1, 100)
        if a <= possibility:
            return True
        else:
            return False

    def stone_process(self, engrave_num):
        if self.engravings[engrave_num][self.e_attempts[engrave_num]]:
            return 0

        ps_now = self.ps[self.pass_streak]
        pass_fail = self.lottery(ps_now)

        if pass_fail:
            self.engravings[engrave_num][self.e_attempts[engrave_num]] = 2
            self.e_attempts[engrave_num] += 1
            return 1

        else:
            self.engravings[engrave_num][self.e_attempts[engrave_num]] = 3
            self.e_attempts[engrave_num] += 1
            return 2

    def stone_engraving(self, user_input: int) -> bool:
        if self.total_attempts < 30:
            temp = self.stone_process(user_input)
            if temp == 1:
                self.pass_streak += 1
                self.engrave_success[user_input] += 1
                if self.pass_streak > 5:
                    self.pass_streak = 5
                self.total_attempts += 1
            elif temp == 2:
                self.pass_streak -= 1
                if self.pass_streak < 0:
                    self.pass_streak = 0
                self.total_attempts += 1
            elif temp == 0:
                pass
            return True
        else:
            return False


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

            def embed_update(self, engraving: list, possibility: int, engrave_success: list):
                self.description = f"현재 성공 확률 `{possibility}%`"
                self.clear_fields()

                def drawer(engrave_list):
                    temp = ""
                    for i in engrave_list:
                        if i == 0:
                            temp += "◻"
                        if i == 2:
                            temp += "🔹"
                        if i == 3:
                            temp += "🔸"
                    return temp

                for i, j in enumerate(engraving):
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
                self.eng_num = number

            async def callback(self, interaction: Interaction) -> Any:
                assert self.view is not None
                view: StoneView = self.view
                if interaction.user.id != view.stone_owner:
                    await interaction.response.send_message("명령어를 실행한 사람만 세공이 가능합니다.\n직접해보기: /세공", ephemeral=True)
                    return
                else:
                    view.simulator.stone_engraving(self.eng_num)
                    view.embed.embed_update(view.simulator.engravings,  # 각인 결과 리스트 전달
                                            view.simulator.ps[view.simulator.pass_streak],  # 현재 성공 확률 전달
                                            view.simulator.engrave_success)  # 각인 결과 전달
                    if view.simulator.total_attempts >= 30:
                        view.embed.on_eng_finish(view.simulator.engrave_success)
                        for child in view.children:
                            child.disabled = True
                            child.style = discord.ButtonStyle.grey
                    await view.response.edit(view=view, embed=view.embed)
                    await interaction.response.defer()

            async def on_error(self, interaction: Interaction, error: Exception) -> None:
                await interaction.response.send_message(f"오류 발생\n```{type(error).__name__} - {error}```")
                traceback.print_tb(error.__traceback__)

        class StoneView(discord.ui.View):
            children: List[StoneButton]

            def __init__(self, stone_owner: int):
                super(StoneView, self).__init__(timeout=120)
                self.response = None
                self.simulator = StoneSimulator()
                self.embed = StoneEmbed()
                self.stone_owner = stone_owner
                for i, j in enumerate(["각인1", "각인2", "디버프"]):
                    self.add_item(StoneButton(i, j))

            async def on_timeout(self) -> None:
                for child in self.children:
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey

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

