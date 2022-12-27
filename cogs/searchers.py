import requests
import asyncio
import csv
import os
import sys
import logging
from urllib.parse import unquote
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
import discord
from datetime import datetime, timezone, timedelta
from discord import app_commands, Interaction
from discord.ext import commands

# 얘는 뭔가요? 번역기가 들어있는 폴더를 가리킵니다.
sys.path.append(os.path.dirname(os.path.abspath(os.path.dirname(__file__))))
GOOGLE_API_KEY = os.environ['GOOGLE_API_KEY']
COVID_API_KEY = unquote(os.environ['COVID_API_KEY'])
TEST_GUILD = discord.Object(667808218910556161)

# 로거 설정
logger = logging.getLogger(__name__)


class SearchCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="이미지", description='구글에서 이미지 검색 결과를 가져옵니다.')
    @app_commands.describe(content='검색 할 내용을 입력하세요')
    async def google_image_search(self, interaction: Interaction, content: str):
        logger.info("infomation")
        try:
            service = build("customsearch", "v1", developerKey=GOOGLE_API_KEY)  # 구글 이미지 서비스 키
            res = service.cse().list(q=content,
                                     cx='88848cdb00483839c',
                                     num=10, searchType='image',
                                     safe='active').execute()['items']  # 검색한 결과는 리스트로 반환됨, 그 중 item 만 취함
        except Exception as e:
            await interaction.response.send_message(f'이미지 검색에 실패하였습니다\n```{type(e).__name__} - {e}```')
            return

        num = 0  # 현재 사용자에게 보여지는 검색 데이터를 가리키는 숫자
        max_page = len(res) - 1  # 총 검색 건수에 대한 숫자, -1 한 이유는 리스트에 사용하기 위해서 0~max_page 가 검색 건 수

        class ImageEmbed(discord.Embed):  # 이미지 검색 결과 리스트 만들기 위한 클래스
            def __init__(self, i):
                super(ImageEmbed, self).__init__()
                self.add_field(name=res[i]['title'], value=f"[➡ 내용 보러가기]({res[i]['image']['contextLink']})")
                self.set_image(url=res[i]['link'])
                self.set_author(name=f"📷 {content}에 대한 이미지 검색 결과")
                self.set_footer(text=f"{max_page+1}개 검색 결과 중 {num+1}번째")

        # 이모지가 추가되었을 때 추가된 이모지가 검색 결과에 달린건지, 검색한 사람이 단건지, 봇이 단게 아닌지, 세 개 중 하나인지 확인
        def check(r, u):
            return msg.id == r.message.id and u != self.bot.user and r.emoji in ['➡', '⬅', '🇽'] and u == interaction.user

        try:
            if res is None:  # 검색 결과가 비어있을 때
                raise Exception('검색 결과를 받아오는데 실패하였습니다.')
            elif not res:  # 검색 결과가 비어있을 때 나는 왜 두 개로 만들었는가? 그건은 2021년의 나만이 안다.
                raise Exception('검색 결과가 없습니다.')

            embed = ImageEmbed(num)
            await interaction.response.send_message(embed=embed)  # 검색 결과 메세지로 보내기

            msg = await interaction.original_response()  # 봇이 보낸 그 메세지를 반환해서 지정
            # 이미지 탐색 위한 이모지 세 개 추가
            await msg.add_reaction('🇽')
            await msg.add_reaction('⬅')
            await msg.add_reaction('➡')

            while True:
                try:
                    # 이모지 달리기를 기다린다...
                    reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
                except asyncio.TimeoutError:  # 30초 지나면 이모지 다 지우고 더 이상 살펴보지 않음
                    await msg.remove_reaction(emoji='🇽', member=self.bot.user)
                    await msg.remove_reaction(emoji='⬅', member=self.bot.user)
                    await msg.remove_reaction(emoji='➡', member=self.bot.user)
                    return
                else:
                    # 이모지가 달리면 그 사람일 때 우선 이모지 지움
                    if user != self.bot.user:
                        await msg.remove_reaction(emoji=reaction.emoji, member=user)
                    # 그리고 입력된 이모지에 따라서 num을 조작하고 (max_page면 그냥 넘어감, x면 지워버림)
                    if reaction.emoji == '➡':
                        if num != max_page:
                            num += 1
                    if reaction.emoji == '⬅':
                        if num != 0:
                            num -= 1
                    if reaction.emoji == '🇽':
                        await msg.delete()
                        return
                    await msg.edit(embed=ImageEmbed(num))  # 바뀐 num에 해당하는 결과를 다시 출력, 메세지 수정
        except Exception as e:
            embed = discord.Embed(title='이미지 표시에 실패하였습니다.', description=f'오류 발생\n```{type(e).__name__} - {e}```')
            await interaction.response.send_message(embed=embed)
            return

    @app_commands.command(name='코로나19', description='공공데이터 포탈에서 최신 코로나19 확진자 정보를 불러옵니다.')
    async def covid19search(self, interaction: Interaction):
        today = datetime.now(tz=timezone(timedelta(hours=9)))
        search_start_date = (today - timedelta(days=7)).strftime('%Y%m%d')
        search_end_date = today.strftime('%Y%m%d')

        # 공공 데이터 포탈에서 코로나19 데이터 받아오는 함수, start_date: 검색 시작하는 날 (7일 전), end_date: 검색 마지막 날 (오늘)
        def corona_parser(start_date, end_date):
            url = 'http://openapi.data.go.kr/openapi/service/rest/Covid19/getCovid19InfStateJson'
            params = {'serviceKey': COVID_API_KEY,
                      'pageNo': '1',
                      'numOfRows': '1',
                      'startCreateDt': '{}'.format(start_date),
                      'endCreateDt': '{}'.format(end_date)}
            logger.info("Retrieving new COVID-19 data from MOHW")

            try:
                req = requests.get(url, params=params)
                soup = BeautifulSoup(req.content, "lxml-xml")  # xml 파서는 왜 쓰면 오류가 날까? -> 해결

                corona_data = []  # 받아온 데이터를 넣어둘 빈 리스트, 아래 for문에서 채워짐
                for i in soup.find_all('item'):  # xml의 모든 item은 7개 (7일 검색했으므로, 가끔 6개 날아옴 (새벽에))
                    corona_data.append(
                        [i.find('stateDt').string, i.find('decideCnt').string, i.find('deathCnt').string])
                    # statEdt: 해당 날짜, decideCnt: 누적 확진 건수, deathCnt: 누적 사망 건수

                # 총 7일의 누적 확진 건 수 이므로, 매일 신규 확진자수를 구하기 위해 하루와 그 다음 날의 누적 확진건수 차를 구함
                for i in range(len(corona_data) - 1):
                    # 해당 날짜에 해당하는 부분에 신규 확진건수 계산하여 append
                    corona_data[i].append(int(corona_data[i][1]) - int(corona_data[i + 1][1]))
                del corona_data[-1]  # 마지막 데이터는 의미 없으므로 제거

                with open('data/coronadata.csv', 'w', encoding='utf-8', newline='') as f:  # csv 파일에 데이터 새로 입력 후 저장
                    wr = csv.writer(f)
                    for row in corona_data:
                        wr.writerow(row)

                return True
            except Exception as e:
                logger.warning(f"{type(e).__name__} - {e}")
                return False

        def corona_data_csv_reader():
            # csv 읽어오는 것을 시도, 만약 없다면 파싱 실행하여 csv 파일 만들고 시작
            try:
                corona_data_csv_read = open('data/coronadata.csv', 'r', encoding='UTF-8')
            except FileNotFoundError:
                corona_parser(search_start_date, search_end_date)
                corona_data_csv_read = open('data/coronadata.csv', 'r', encoding='UTF-8')

            corona_data_csv = csv.reader(corona_data_csv_read)

            corona_data_table_temp = []

            for line in corona_data_csv:  # 받아온 데이터를 리스트에 기록
                corona_data_table_temp.append(line)

            corona_data_csv_read.close()
            logger.info('COVID-19 data successfully read')
            return corona_data_table_temp  # 데이터 담은 리스트 반환

        def embed_maker():  # 출력할 embed 만드는 함수, Class 로 대체할 수 있지 않을까?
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
            # 받아온 데이터의 가장 최신 날짜가 오늘의 날짜와 같은지 확인
            if corona_data_table[0][0] == str(search_end_date):  # 맞다면 바로 데이터로 embed 제작
                embed = embed_maker()
            else:
                logger.info("코로나19 데이터와 현재 날짜가 일치하지 않음.\n")  # 다르면 새로운 데이터 받아오기 시도
                corona_parser(search_start_date, search_end_date)
                corona_data_table = corona_data_csv_reader()
                embed = embed_maker()

        except IndexError:  # 받아온 데이터가 비어서 오류 발생할 경우 새 데이터 받아오기 시도
            logger.warning("코로나19 데이터가 존재하지 않음\n")
            corona_parser(search_start_date, search_end_date)
            corona_data_table = corona_data_csv_reader()
            embed = embed_maker()

        except Exception as e:  # 그래도 실패할 경우 그냥 포기
            logger.warning(e)
            embed = discord.Embed(title="코로나19 데이터 다운로드 실패\n")

        # 질병관리청 바로가기 버튼을 채팅에 보내주기 위해 버튼 정의 후 view 만들어서 추가
        button = discord.ui.Button(style=discord.ButtonStyle.url, label='질병관리청 정보센터', url='http://ncov.mohw.go.kr/')
        view = discord.ui.View().add_item(button)
        await interaction.response.send_message(embed=embed, view=view)

    @app_commands.command(name='롤', description='소환사의 롤 전적을 가져옵니다.')
    @app_commands.guilds(TEST_GUILD)  # 완성 안 한 기능이라서 우선 테스트 길드에서만 사용 가능하게 설정해둠.
    async def lol_search(self, interaction: Interaction, *, name: str) -> None:
        tier_colour = {
            "Unranked": 0xFFFFFF,
            "Iron": 0x7D7D7D,
            "Bronze": 0x805C4E,
            "Silver": 0x5F6E71,
            "Gold": 0xBFA96D,
            "Platinum": 0x87C2BC,
            "Diamond": 0xA9F0EF,
            "Master": 0xC188D5,
            "Grandmaster": 0xEC5D63,
            "Challenger": 0xFFFF00
        }  # 임베드 색 지정하려고 넣은 딕셔너리

        # 파싱 위한 bs 설정
        hdr = {'Accept-Language': 'ko_KR,en;q=0.8', 'User-Agent': 'Mozilla/5.0'}
        url = 'http://fow.kr/find/' + name
        req = requests.get(url, headers=hdr)
        html = req.text
        soup = BeautifulSoup(html, 'html.parser')

        try:
            output = {"name": soup.find("span", class_="username").get_text}  # 받아온 데이터 담을 곳
        except Exception as e:
            print(f"롤 전적 데이터 Fow.kr 접속 실패{type(e).__name__} - {e}")
            await interaction.response.send_message("Fow.kr 접속에 실패하여 데이터를 받아오지 못했어요..")
            return

        temp = soup.find("div", class_="table_summary").find_all("br")
        print(temp)

    @app_commands.command(name='번역', description='입력한 문장을 번역합니다.')
    async def translate(self, interaction: Interaction, *, text: str) -> None:
        from functions.translation import Translator
        translator = Translator()
        result = {"source": "", "target": "", "result": {}}
        who_used_this = interaction.user.id

        try:
            result["source"] = translator.detect(text)['language']
        except Exception as e:
            print(f"번역기 오류{type(e).__name__} - {e}")
            await interaction.response.send_message(f"번역기 접속에 실패했어요..\n```{type(e).__name__} - {e}```")
            return

        class TargetSelect(discord.ui.Select):
            def __init__(self):
                options = []
                for i in translator.languages.keys():
                    options.append(discord.SelectOption(label=i, value=translator.languages[i]))
                super().__init__(custom_id="target",
                                 placeholder='번역할 언어',
                                 min_values=1,
                                 max_values=1,
                                 options=options
                                 )

            async def callback(self, interaction: Interaction):
                if interaction.user.id != who_used_this:
                    return
                result["target"] = self.values[0]
                await interaction.response.defer()

        class TranslateEmbed(discord.Embed):
            def __init__(self, variables: dict):
                super().__init__(
                    title=f"{translator.emoji[result['source']][0]}{translator.emoji[result['source']][1]} ({result['source']}) "
                          f"➨ "
                          f"{translator.emoji[result['target']][0]}{translator.emoji[result['target']][1]} ({result['target']})")
                self.add_field(name="원문", value=result["result"]['input'], inline=False)
                self.add_field(name="번역문", value=result["result"]['translatedText'], inline=False)
                self.set_author(name="번역된 결과는 다음과 같아요")
                self.set_footer(text="Powered by Google Cloud Translation")

        class TranslateButton(discord.ui.Button):
            def __init__(self):
                super().__init__(label='번역하기', style=discord.ButtonStyle.primary, custom_id="translate")

            async def callback(self, interaction: Interaction):
                """
                버튼이 눌리면 result에 저장된 언어를 번역기에 넣어 번역을 시도하고 번역된 내용을 임베드로 보여줌
                :param interaction:
                :return:
                """
                # 에러 핸들러는 translator.py에 있음
                result["result"] = translator.translate(text, result['source'], result['target'])
                await interaction.response.send_message(embeds=[TranslateEmbed(result)])

        class TranslatorView(discord.ui.View):
            """
            번역기 뷰
            처음에 뷰를 출력 -> 번역할 언어 선택 -> 번역 버튼 누르면 번역 결과 출력
            """
            children = [TargetSelect(), TranslateButton()]

            def __init__(self):
                super().__init__()
                self.add_item(TargetSelect())
                self.add_item(TranslateButton())
                self.response = None
                self.timeout = 60

            async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
                for child in self.children:  # 모든 버튼에 대해서 다음 실행
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey
                await self.response.edit(view=self)  # 바꾼 내역으로 내용 최신화

        view = TranslatorView()
        await interaction.response.send_message(f"입력된 문장: `{text}`\n감지된 언어: `{translator.emoji[result['source']][0]}`"
                                                f"\n\n번역할 언어를 선택해주세요.", view=view, ephemeral=True)
        view.response = await interaction.original_response()


@app_commands.context_menu(name='번역')
async def translate(interaction: Interaction, message: discord.Message) -> None:
    from functions.translation import Translator
    translator = Translator()  # 번역기 호출

    class SourceSelect(discord.ui.Select):
        """
        번역할 언어 선택하는 셀렉트박스
        """
        def __init__(self):
            options = [discord.SelectOption(label='자동 인식', value='자동 인식')]
            for i in list(translator.languages.keys()):
                options.append(discord.SelectOption(label=i, value=translator.languages[i]))
            super().__init__(custom_id="source",
                             placeholder='원문의 언어',
                             min_values=1,
                             max_values=1,
                             options=options
                             )

        async def callback(self, interaction: Interaction):
            assert self.view is not None
            view: TranslatorView = self.view

            if self.values[0] == "자동 인식":  # 유저가 자동인식을 선택한 경우 언어를 자동으로 인식
                self.view.lang["source"] = translator.detect(message.content)['language']
                self.view.lang["source_emo"] = translator.emoji[self.view.lang['source']]
            else:
                self.view.lang["source"] = self.values[0]
                self.view.lang["source_emo"] = translator.emoji[self.values[0]]

            await interaction.response.defer()

    class TargetSelect(discord.ui.Select):
        def __init__(self):
            options = []
            for i in translator.languages.keys():
                options.append(discord.SelectOption(label=i, value=translator.languages[i]))
            super().__init__(custom_id="target",
                             placeholder='번역할 언어',
                             min_values=1,
                             max_values=1,
                             options=options
                             )

        async def callback(self, interaction: Interaction):
            assert self.view is not None
            view: TranslatorView = self.view

            self.view.lang["target"] = self.values[0]
            self.view.lang["target_emo"] = translator.emoji[self.values[0]]
            await interaction.response.defer()

    class TranslateEmbed(discord.Embed):
        def __init__(self, variables: dict):
            super().__init__(title=f"{variables['source_emo'][1]}{variables['source_emo'][0]} ({variables['source']}) ➨ {variables['target_emo'][1]}{variables['target_emo'][0]} ({variables['target']})")
            self.add_field(name="원문", value=variables["result"]['input'], inline=False)
            self.add_field(name="번역문", value=variables["result"]['translatedText'], inline=False)
            self.set_author(name="번역된 결과는 다음과 같아요")
            self.set_footer(text="Powered by Google Cloud Translation")

    class TranslateButton(discord.ui.Button):
        def __init__(self):
            super().__init__(label='번역하기', style=discord.ButtonStyle.primary, custom_id="translate")

        async def callback(self, interaction: Interaction):
            """
            버튼이 눌리면 self.view.lang에 저장된 언어를 번역기에 넣어 번역을 시도하고 번역된 내용을 임베드로 보여줌
            :param interaction:
            :return:
            """
            assert self.view is not None
            view: TranslatorView = self.view

            # 에러 핸들러는 translator.py에 있음
            self.view.lang["result"] = translator.translate(message.content, self.view.lang['source'], self.view.lang['target'])
            await message.reply(embeds=[TranslateEmbed(view.lang)])
            await interaction.response.defer()

    class TranslatorView(discord.ui.View):
        """
        번역기 뷰
        처음에 뷰를 출력 -> 원문의 언어 선택, 번역할 언어 선택 -> 번역 버튼 누르면 번역 결과 출력
        """
        children = [SourceSelect(), TargetSelect(), TranslateButton()]

        def __init__(self):
            super().__init__()
            self.add_item(SourceSelect())
            self.add_item(TargetSelect())
            self.add_item(TranslateButton())
            self.lang = {"source": "en",
                         "target": "ko",
                         "result": "번역 중입니다..",
                         "source_emo": translator.emoji["en"],
                         "target_emo": translator.emoji["ko"]
                         }  # 임베드 만들 때 넘겨줄 변수들
            self.response = None

        async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
            for child in self.children:  # 모든 버튼에 대해서 다음 실행
                child.disabled = True
                child.style = discord.ButtonStyle.grey
            await self.response.edit(view=self)  # 바꾼 내역으로 내용 최신화

    view = TranslatorView()
    await interaction.response.send_message(view=view, ephemeral=True)
    view.response = await interaction.original_response()
    return


# Function to add cogs to bot command tree
async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SearchCommands(bot))
    bot.tree.add_command(translate)
