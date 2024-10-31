import requests
import asyncio
import os
import sys
import logging
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
import discord
from discord import app_commands, Interaction
from discord.ext import commands

# 얘는 뭔가요? 번역기가 들어있는 폴더를 가리킵니다.
sys.path.append(os.path.dirname(os.path.abspath(os.path.dirname(__file__))))
GOOGLE_API_KEY = '***REMOVED***' # os.environ['GOOGLE_API_KEY']
TEST_GUILD = discord.Object(667808218910556161)

# 로거 설정
logger = logging.getLogger(__name__)


class SearchCommands(commands.Cog):
    """
    이 cog는 구글 어쩌구를 사용하는 명령어들을 모아놓은 cog입니다.
    """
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

    @app_commands.command(name='롤', description='소환사의 롤 전적을 가져옵니다.')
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
            logger.warning(f"롤 전적 데이터 Fow.kr 접속 실패{type(e).__name__} - {e}")
            await interaction.response.send_message("Fow.kr 접속에 실패하여 데이터를 받아오지 못했어요..")
            return

        temp = soup.find("div", class_="table_summary").find_all("br")
        print(temp)

    @app_commands.command(name='번역', description='입력한 문장을 번역합니다.')
    async def translate(self, interaction: Interaction, *, text: str) -> None:
        """
        어떻게 작동하나요?
        1) 명령어 실행되면 유저가 입력한 문구가 전달됨.
        2) 입력된 문구를 구글 API에서 언어 인식
        3) 인식한 언어와 입력된 문구를 출력하고, SelectMenu를 통해 번역할 언어 선택
        4) Button 누르면 번역하고 임베드로 출력
        :param interaction:
        :param text:
        :return:
        """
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
                    title=f"{translator.emoji[variables['source']][0]} {translator.emoji[variables['source']][1]}"
                          f" ➨ "
                          f"{translator.emoji[variables['target']][0]}{translator.emoji[variables['target']][1]}")
                self.add_field(name="원문", value=variables["result"]['input'], inline=False)
                self.add_field(name="번역문", value=f"```{variables['result']['translatedText']}```", inline=False)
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
            options = [discord.SelectOption(label='자동 인식', value='자동 인식', emoji="🔮", default=True)]
            for i in list(translator.emoji.keys()):
                options.append(discord.SelectOption(label=translator.emoji[i][0], value=i, emoji=translator.emoji[i][1]))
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
                view.lang["source"] = translator.detect(message.content)['language']
                view.lang["source_emo"] = translator.emoji[self.view.lang['source']]
            else:
                view.lang["source"] = self.values[0]
                view.lang["source_emo"] = translator.emoji[self.values[0]]

            for i in view.children[0].options:
                i.default = False
                if i.value == self.values[0]:
                    i.default = True

            if view.lang["target"] == view.lang["source"]:
                view.children[2].disabled = True        # 같은 언어를 선택했으므로 비활성화
                view.children[2].style = discord.ButtonStyle.grey
                await view.response.edit(content=f'## 원문의 언어와 번역할 언어는 같을 수 없습니다! 다시 선택하세요!\n'
                                                 f'원문의 언어: `{view.lang["source_emo"][0]}`\n'
                                                 f'번역할 언어: `{view.lang["target_emo"][0]}`', view=view)
                await interaction.response.defer()
            else:
                view.children[2].disabled = False       # 번역준비 완료!
                view.children[2].style = discord.ButtonStyle.primary
                await view.response.edit(content=f'## 번역할 언어를 선택하세요\n'
                                                 f'원문의 언어: `{view.lang["source_emo"][0]}`\n'
                                                 f'번역할 언어: `{view.lang["target_emo"][0]}`', view=view)
                await interaction.response.defer()

    class TargetSelect(discord.ui.Select):
        def __init__(self, selected_option=None):
            options = []
            for i in translator.emoji.keys():
                options.append(discord.SelectOption(label=translator.emoji[i][0], value=i, emoji=translator.emoji[i][1]))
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
            for i in view.children[1].options:
                i.default = False
                if i.value == self.values[0]:
                    i.default = True

            if view.lang["target"] == view.lang["source"]:
                view.children[2].disabled = True        # 같은 언어를 선택했으므로 비활성화
                view.children[2].style = discord.ButtonStyle.grey
                await view.response.edit(content=f'## 원문의 언어와 번역할 언어는 같을 수 없습니다! 다시 선택하세요!\n'
                                                 f'원문의 언어: `{view.lang["source_emo"][0]}`\n'
                                                 f'번역할 언어: `{view.lang["target_emo"][0]}`', view=view)
                await interaction.response.defer()
            else:
                view.children[2].disabled = False       # 번역준비 완료!
                view.children[2].style = discord.ButtonStyle.primary
                await view.response.edit(content=f'## 번역할 언어를 선택하세요\n'
                                                 f'원문의 언어: `{view.lang["source_emo"][0]}`\n'
                                                 f'번역할 언어: `{view.lang["target_emo"][0]}`', view=view)
                await interaction.response.defer()

    class TranslateEmbed(discord.Embed):
        def __init__(self, variables: dict):
            super().__init__(title=variables['result']['translatedText'])
            self.add_field(name=f"{variables['source_emo'][1]} {variables['source_emo'][0]} ➨ {variables['target_emo'][1]} {variables['target_emo'][0]}", value="", inline=False)
            self.set_footer(text="Powered by Google Cloud Translation")

    class TranslateButton(discord.ui.Button):
        def __init__(self):
            super().__init__(label='번역하기', style=discord.ButtonStyle.primary, custom_id="translate_btn")

        async def callback(self, interaction: Interaction):
            """
            버튼이 눌리면 self.view.lang에 저장된 언어를 번역기에 넣어 번역을 시도하고 번역된 내용을 임베드로 보여줌
            :param interaction:
            :return:
            """
            assert self.view is not None
            view: TranslatorView = self.view

            # 에러 핸들러는 translator.py에 있음, 만약 에러가 생기면 return 값의 is_error returns True
            self.view.lang["result"] = translator.translate(message.content, self.view.lang['source'], self.view.lang['target'])
            if not self.view.lang["result"]["is_error"]:
                await message.reply(embeds=[TranslateEmbed(view.lang)])
                await interaction.response.defer()
            else:
                await interaction.response.send_message(f'번역 실패, 번역 조건을 다시 확인해주세요.\n{self.view.lang["result"]["translatedText"]}', ephemeral=True)

    class TranslatorView(discord.ui.View):
        """
        번역기 뷰
        처음에 뷰를 출력 -> 원문의 언어 선택, 번역할 언어 선택 -> 번역 버튼 누르면 번역 결과 출력
        """
        def __init__(self):
            super().__init__()
            self.add_item(SourceSelect())
            self.add_item(TargetSelect())
            self.add_item(TranslateButton())
            self.lang = {"source": translator.detect(message.content)['language'],
                         "target": "선택되지 않음",
                         "result": "번역 중입니다..",
                         "source_emo": None,
                         "target_emo": ["선택되지 않음", "❌"]
                         }  # 임베드 만들 때 넘겨줄 변수들
            self.lang['source_emo'] = translator.emoji[self.lang['source']]
            self.response = None
            self.children[2].disabled = True
            self.children[2].style=discord.ButtonStyle.grey

        async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
            for child in self.children:  # 모든 버튼에 대해서 다음 실행
                child.disabled = True
                child.style = discord.ButtonStyle.grey
            await self.response.edit(view=self)  # 바꾼 내역으로 내용 최신화

    view = TranslatorView()
    await interaction.response.send_message(content=f'## 번역할 언어를 선택하세요\n원문의 언어: `{view.lang["source_emo"][0]}`\n번역할 언어: `선택되지 않음`', view=view, ephemeral=True)
    view.response = await interaction.original_response()
    return


@app_commands.context_menu(name="한국어로 번역")
async def translate_to_kor(interaction: Interaction, message: discord.Message) -> None:
    from functions.translation import Translator
    translator = Translator()  # 번역기 호출

    class TranslateEmbed(discord.Embed):
        def __init__(self, variables: dict):
            super().__init__(title=variables['result']['translatedText'])
            self.add_field(name=f"{variables['source_emo'][1]} {variables['source_emo'][0]} ➨ {variables['target_emo'][1]} {variables['target_emo'][0]}", value="", inline=False)
            self.set_footer(text="Powered by Google Cloud Translation")

    lang = {"source": translator.detect(message.content)['language'],
            "target": "ko",
            "result": "번역 중입니다..",
            "source_emo": None,
            "target_emo": ["한국어", "🇰🇷"]
            }  # 임베드 만들 때 넘겨줄 변수들
    lang['source_emo'] = translator.emoji[lang['source']]

    if lang['source'] == lang['target']:
        await interaction.response.send_message(f'## 이미 읽을 수 있으시잖아요..!\n`한국어는 한국어로 번역할 수 없습니다`', ephemeral=True)
    else:
        # 에러 핸들러는 translator.py에 있음, 만약 에러가 생기면 return 값의 is_error returns True
        lang["result"] = translator.translate(message.content, lang["source"], 'ko')
        if not lang["result"]["is_error"]:
            await interaction.response.send_message(f'## 번역 성공..!', ephemeral=True)
            await message.reply(embeds=[TranslateEmbed(lang)])
        else:
            await interaction.response.send_message(f'번역 실패, 번역 조건을 다시 확인해주세요.\n{lang["result"]["translatedText"]}', ephemeral=True)
    return


# Function to add cogs to bot command tree
async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SearchCommands(bot))
    bot.tree.add_command(translate)
    bot.tree.add_command(translate_to_kor)
