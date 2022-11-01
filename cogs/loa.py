import discord
import requests
import json
from discord import app_commands, Interaction
from discord.ext import commands
from bs4 import BeautifulSoup

TEST_GUILD = discord.Object(667808218910556161)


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


class LoaEmbed(discord.Embed):
    def __init__(self, data: dict):
        super(LoaEmbed, self).__init__(title=data['itemlv'],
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


class LoaCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="로아", description="로스트아크 전투정보실 정보를 가져옵니다.")
    @app_commands.describe(character_id="검색할 캐릭터의 이름을 입력하세요.")
    async def loa_search(self, interaction: Interaction, character_id: str):
        class LoaSearchView(discord.ui.View):
            def __init__(self):
                super(LoaSearchView, self).__init__(timeout=30)
                self.embed = LoaEmbed(loa_searcher(character_id))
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


# Function to add cogs to bot command tree
async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(LoaCommands(bot))

