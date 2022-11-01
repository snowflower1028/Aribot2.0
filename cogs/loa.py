import discord
import requests
import random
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

    # 서버와 길드*
    output = {'server': soup.find('span', class_='profile-character-info__server').get_text()[1:]}
    try:
        output['guild'] = soup.find('div', class_='game-info__guild').find_all('span')[1].get_text()
    except:
        output['guild'] = '-'

    # 직업
    output['job'] = soup.find('img', class_='profile-character-info__img').attrs['alt']
    output['jobicon'] = soup.find('img', class_='profile-character-info__img').attrs['src']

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
    output['crt'] = temp[1].get_text()
    output['spc'] = temp[3].get_text()
    output['jeab'] = temp[5].get_text()
    output['sinsok'] = temp[7].get_text()
    output['inne'] = temp[9].get_text()
    output['suk'] = temp[11].get_text()

    # 각인
    temp = soup.find('div', class_='profile-ability-engrave').find_all('span')
    eng_temp = ''
    if not temp:
        eng_temp += '활성화된 각인 없음'
    else:
        for i in temp:
            eng_temp += str(i.get_text())
            eng_temp += '\n'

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

    # 출력
    embed = discord.Embed(title=output['itemlv'],
                          description='`원정대레벨`: ' + output['expedlv'] + '\n`전투 레벨`: ' + output['charlv'])
    embed.set_author(name=character_id + ' - ' + output['job'],
                     url=url,
                     icon_url=output['jobicon'])
    embed.add_field(name='소속',
                    value='`서버`: ' + output['server'] + '\n`길드`: ' + output['guild'],
                    inline=False)
    embed.add_field(name='기본 특성',
                    value='`공격력`: ' + output['atk'] + '\n`생명력`: ' + output['def'],
                    inline=False)
    embed.add_field(name='전투 특성',
                    value='`치명` ' + output['crt'] + '\n`특화` ' + output['spc'] + '\n`신속` ' + output['sinsok']
                          + '\n`제압` ' + output['jeab'] + '\n`인내` ' + output['inne'] + '\n`숙련` ' + output['suk'],
                    inline=True)
    embed.add_field(name='각인 효과',
                    value=f"```{eng_temp}```", inline=True)
    embed.add_field(name='장비',
                    value=f"```{output['equipment']}```", inline=True)

    return [embed, output['avatar']]


class LoaCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="로아", description="로스트아크 전투정보실 정보를 가져옵니다.")
    @app_commands.describe(character_id="검색할 캐릭터의 이름을 입력하세요.")
    async def loa_search(self, interaction: Interaction, character_id: str):
        await interaction.response.send_message(embed=discord.Embed(title="캐릭터 정보 불러오는 중"))
        message_sent = await interaction.original_response()

        embed = loa_searcher(character_id)

        button1 = discord.ui.Button(style=discord.ButtonStyle.url,
                                   label='전투정보실',
                                   url='https://lostark.game.onstove.com/Profile/Character/' + character_id)
        button2 = discord.ui.Button(style=discord.ButtonStyle.url,
                                   label='로아와',
                                   url='https://loawa.com/char/' + character_id)
        
        class AvatarButton(discord.ui.Button):
            def __init__(self):
                super(AvatarButton, self).__init__(style=discord.ButtonStyle.blurple, label="아바타 사진 펼치기")

            async def callback(self, interaction: Interaction):
                self.style = discord.ButtonStyle.grey
                self.disabled = True
                await message_sent.edit(embed=embed[0].set_image(url=embed[1]))

        button3 = AvatarButton()

        view = discord.ui.View().add_item(button1)
        view.add_item(button2)
        view.add_item(button3)

        await message_sent.edit(embed=embed[0], view=view)


# Function to add cogs to bot command tree
async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(LoaCommands(bot))

