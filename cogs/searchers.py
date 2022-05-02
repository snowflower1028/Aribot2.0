import requests
import asyncio
import csv
from urllib.parse import unquote
import lxml
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
import discord
from datetime import datetime, timezone, timedelta
from discord import app_commands, Interaction
from discord.ext import commands
from for_beta import csv_update

GOOGLE_API_KEY = '***REMOVED***'
COVID_API_KEY = unquote('***REMOVED***')
MY_GUILD = discord.Object(id=667808218910556161)


class SearchCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="이미지", description='구글에서 이미지 검색 결과를 가져옵니다.')
    # @app_commands.guilds(MY_GUILD)
    @app_commands.describe(content='검색 할 내용을 입력하세요')
    async def google_image_seach(self, interaction: Interaction, content: str):
        csv_update('이미지')
        try:
            service = build("customsearch", "v1", developerKey=GOOGLE_API_KEY)
            res = service.cse().list(q=content,
                                     cx='88848cdb00483839c',
                                     num=10, searchType='image',
                                     safe='active').execute()['items']
        except Exception as e:
            await interaction.response.send_message(f'이미지 검색에 실패하였습니다\n```{e}```')
            return

        num = 0
        max_page = len(res) - 1

        class ImageEmbed(discord.Embed):
            def __init__(self, i):
                super(ImageEmbed, self).__init__()
                self.add_field(name=res[i]['title'], value=f"[➡ 내용 보러가기]({res[i]['image']['contextLink']})")
                self.set_image(url=res[i]['link'])
                self.set_author(name=f"📷 {content}에 대한 이미지 검색 결과")
                self.set_footer(text=f"{max_page}개 검색 결과 중 {num+1}번째")

        def check(r, u):
            return msg.id == r.message.id and u != self.bot.user and r.emoji in ['➡', '⬅', '🇽'] and u == interaction.user

        try:
            if res is None:
                raise Exception('검색 결과를 받아오는데 실패하였습니다.')
            elif not res:
                raise Exception('검색 결과가 없습니다.')

            embed = ImageEmbed(num)
            await interaction.response.send_message(embed=embed)

            msg = await interaction.original_message()
            await msg.add_reaction('🇽')
            await msg.add_reaction('⬅')
            await msg.add_reaction('➡')

            while True:
                try:
                    reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
                except asyncio.TimeoutError:
                    await msg.remove_reaction(emoji='🇽', member=self.bot.user)
                    await msg.remove_reaction(emoji='⬅', member=self.bot.user)
                    await msg.remove_reaction(emoji='➡', member=self.bot.user)
                    return
                else:
                    if user != self.bot.user:
                        await msg.remove_reaction(emoji=reaction.emoji, member=user)
                    if reaction.emoji == '➡':
                        if num != max_page:
                            num += 1
                    if reaction.emoji == '⬅':
                        if num != 0:
                            num -= 1
                    if reaction.emoji == '🇽':
                        await msg.delete()
                        return
                    await msg.edit(embed=ImageEmbed(num))
        except Exception as e:
            embed = discord.Embed(title='이미지 검색에 실패하였습니다.', description='오류 발생\n```{}```'.format(e))
            await interaction.response.send_message(embed=embed)
            return

    @app_commands.command(name='코로나19', description='공공데이터 포탈에서 최신 코로나19 확진자 정보를 불러옵니다.')
    # @app_commands.guilds(MY_GUILD)
    async def covid19search(self, interaction: Interaction):
        csv_update('코로나19')
        today = datetime.now(tz=timezone(timedelta(hours=9)))
        search_start_date = (today - timedelta(days=7)).strftime('%Y%m%d')
        search_end_date = today.strftime('%Y%m%d')

        def corona_parser(start_date, end_date):
            url = 'http://openapi.data.go.kr/openapi/service/rest/Covid19/getCovid19InfStateJson'
            params = {'serviceKey': COVID_API_KEY,
                      'pageNo': '1',
                      'numOfRows': '1',
                      'startCreateDt': '{}'.format(start_date),
                      'endCreateDt': '{}'.format(end_date)}
            print("Retrieving new COVID-19 data from MOHW")

            try:
                req = requests.get(url, params=params)
                soup = BeautifulSoup(req.content, "html.parser")
                corona_data = []

                for i in soup.find_all('item'):
                    corona_data.append(
                        [i.find('statedt').string, i.find('decidecnt').string, i.find('deathcnt').string])

                for i in range(len(corona_data) - 1):
                    corona_data[i].append(int(corona_data[i][1]) - int(corona_data[i + 1][1]))
                del corona_data[-1]

                with open('coronadata.csv', 'w', encoding='utf-8', newline='') as f:
                    wr = csv.writer(f)

                    for row in corona_data:
                        wr.writerow(row)

                return True
            except Exception as e:
                print(e)
                return False

        def corona_data_csv_reader():
            try:
                corona_data_csv_read = open('coronadata.csv', 'r', encoding='UTF-8')
            except FileNotFoundError:
                corona_parser(search_start_date, search_end_date)
                corona_data_csv_read = open('coronadata.csv', 'r', encoding='UTF-8')

            corona_data_csv = csv.reader(corona_data_csv_read)

            corona_data_table_temp = []

            for line in corona_data_csv:
                corona_data_table_temp.append(line)

            corona_data_csv_read.close()
            print('COVID-19 data successfully read')
            return corona_data_table_temp

        def embed_maker():
            today_description = '{}년 {}월 {}일 기준 확진자 데이터'.format(corona_data_table[0][0][:4],
                                                                corona_data_table[0][0][4:6],
                                                                corona_data_table[0][0][6:])
            week_decide_description = '지난 일주일 평균: {:,}명```\n'.format(
                (int(corona_data_table[0][1]) - int(corona_data_table[-1][1])) // len(corona_data_table))
            days = 0
            for i in corona_data_table:
                week_decide_description += ' {}-{}-{} (D-{}): {:,}명 \n'.format(i[0][:4], i[0][4:6], i[0][6:], days,
                                                                               int(i[3]))
                days += 1
            week_decide_description += '```'

            corona_embed = discord.Embed(title='코로나19 확진자 데이터', description=today_description, color=0x00FF00)
            corona_embed.add_field(name='신규 확진', value='{:,} 명'.format(int(corona_data_table[0][3])), inline=True)
            corona_embed.add_field(name='누적 확진', value='{:,} 명'.format(int(corona_data_table[0][1])), inline=True)
            corona_embed.add_field(name='누적 사망', value='{:,} 명'.format(int(corona_data_table[0][2])), inline=True)
            corona_embed.add_field(name='최근 7일 신규 확진 수', value=week_decide_description, inline=False)
            corona_embed.set_thumbnail(
                url='https://cdn.discordapp.com/attachments/667808218910556167/947581730422919328/face-mask.png')
            return corona_embed

        corona_data_table = corona_data_csv_reader()

        try:
            if corona_data_table[0][0] == str(search_end_date):
                embed = embed_maker()
            else:
                print("코로나19 데이터와 현재 날짜가 일치하지 않음.\n")
                corona_parser(search_start_date, search_end_date)
                corona_data_table = corona_data_csv_reader()
                embed = embed_maker()

        except IndexError:
            print("코로나19 데이터가 존재하지 않음\n")
            corona_parser(search_start_date, search_end_date)
            corona_data_table = corona_data_csv_reader()
            embed = embed_maker()

        except Exception as e:
            print(e)
            embed = discord.Embed(title="코로나19 데이터 다운로드 실패\n")

        button = discord.ui.Button(style=discord.ButtonStyle.url, label='질병관리청 정보센터', url='http://ncov.mohw.go.kr/')
        view = discord.ui.View().add_item(button)
        await interaction.response.send_message(embed=embed, view=view)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SearchCommands(bot))
