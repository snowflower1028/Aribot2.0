import discord
import logging
import random
from datetime import datetime, timezone, timedelta
from discord import app_commands, Interaction
from discord.ext import commands

# 로거 설정
logger = logging.getLogger(__name__)
logger.setLevel(level=logging.INFO)
formatter = logging.Formatter('[%(asctime)s][%(levelname)s|%(filename)s:%(lineno)s] >> %(message)s')
ch = logging.StreamHandler()
ch.setFormatter(formatter)
logger.addHandler(ch)


class DefaultCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="안녕", description='안녕!')
    async def hello_kor(self, interaction: Interaction) -> None:
        server_time = datetime.now(timezone.utc)
        await interaction.response.send_message(f"안녕, {interaction.user.display_name}!\n"
                                                f"`API 레이턴시 {round(self.bot.latency * 1000)}ms, "
                                                f"Gateway 레이턴시 [측정중]sec`")
        message_sent = await interaction.original_message()
        ping = message_sent.created_at - server_time
        print(ping.microseconds)
        await message_sent.edit(content=f"안녕, {interaction.user.display_name}!\n"
                                        f"`Gateway 레이턴시 {round(self.bot.latency * 1000)}ms, "
                                        f"API 레이턴시 {ping.seconds}sec {str(ping.microseconds)[:3]}ms`")
        return

    @app_commands.command(name="프로필", description='유저의 프로필을 불러옵니다.')
    @app_commands.describe(member='어떤 유저의 프로필을 보고 싶으신가요?')
    async def show_profile(self, interaction: Interaction, member: discord.Member) -> None:
        try:
            embed = discord.Embed(title=member.nick, description='{}'.format(member), color=0x1F75FE)
            embed.set_image(url=member.avatar)
            today = discord.utils.utcnow() - timedelta(hours=9)  # 오늘 날짜

            birth_day = member.created_at  # 계정 생성일
            days_from_create = today - birth_day
            temp = '{} \n(가입한지 {}일 째)'.format(birth_day.strftime('%Y-%m-%d %H:%M'), days_from_create.days)
            embed.add_field(name='계정생성', value=temp, inline=True)

            join_day = member.joined_at  # 서버 참여일
            days_from_join = today - join_day
            temp = '{} \n(함께한지 {}일 째)'.format(join_day.strftime('%Y-%m-%d %H:%M'), days_from_join.days)
            embed.add_field(name='{} 참가'.format(interaction.guild.name), value=temp, inline=True)

            await interaction.response.send_message(embed=embed)
            return
        except Exception as e:
            logger.error(f"{type(e).__name__} - {e}")
            await interaction.response.send_message(f"***오류 발생!***\n```{type(e).__name__} - {e}```")

    @app_commands.command(name="선착순", description="30초 이내에 버튼을 누른 선착순 N명을 표시합니다.")
    @app_commands.describe(how_many='몇 명을 모집하고 싶으신가요?', reason='무엇을 위해 모집하나요?')
    async def who_comes_first(self, interaction: Interaction, how_many: int, reason: str) -> None:
        # 임베드 생성, 현재 인원과 확인 누른 명단을 입력받음.
        class DisplayEmbed(discord.Embed):
            def __init__(self, i, member_list):
                super(DisplayEmbed, self).__init__()
                self.title = f"{interaction.user.display_name}님이 선착순 {how_many}명을 모집합니다!"
                self.description = f"{reason}\n`{how_many - i}명 남음`"
                self.add_field(name="당첨자", value=member_list)
                self.color = 0x00FF00

        # 버튼 포함된 뷰 생성, 최대 몇 명 까지인지 입력 받음.
        class ButtonPaginator(discord.ui.View):
            def __init__(self, max_number):
                self.max_number = max_number
                self.number = 0  # 현재 누른 사람의 수
                self.who_pressed = ''  # 현재 누른 사람(닉네임)의 명단을 저장할 문자열
                self.who_pressed_list = []  # 현재 누른 사람(id)의 명단을 저장할 리스트 (중복 확인하기 위한 용도)
                self.embed = DisplayEmbed(0, '아직 아무도 누르지 않았어요')  # 처음에는 아무도 누르지 않았다고 표시
                self.response = None  # 타임아웃 된 이후에 작동하게 하기 위한 인스턴스
                super(ButtonPaginator, self).__init__(timeout=30)

            @discord.ui.button(label='저요!', style=discord.ButtonStyle.blurple, disabled=False)  # 버튼 생성
            async def press_this_button(self, interaction: Interaction, button: discord.ui.Button) -> None:
                self.number += 1  # 버튼 눌리면 누른 사람 수 증가
                if interaction.user.id in self.who_pressed_list:  # 만약 누른 사람이 누른 적 있다면 경고 출력
                    await interaction.response.send_message("😢 한 번만 참여할 수 있습니다.", ephemeral=True)
                else:  # 아니라면 문자열과 명단에 각 닉네임과 id를 저장
                    self.who_pressed += f'{str(self.number)}. {interaction.user.mention}'
                    self.who_pressed_list.append(interaction.user.id)
                    if self.number >= self.max_number:  # 만약 이 사람 포함해서 최대 인원 넘으면 버튼 비활성화 후 중단
                        button.disabled = True
                        button.label = "모집 종료!"
                        button.style = discord.ButtonStyle.grey
                        self.stop()
                    else:  # 최대 인원 아래라면 문자열 마지막에 줄바꿈 추가
                        self.who_pressed += '\n'
                    self.embed = DisplayEmbed(self.number, self.who_pressed)  # 임베드를 현재 명단으로 내용 바꾼 것으로 바꿈
                    await interaction.response.edit_message(embed=self.embed, view=self)  # 버튼 및 임베드 변경 내용 최신화

            async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
                for child in self.children:  # 모든 버튼에 대해서 다음 실행 (셀렉션 메뉴 만들 때도 똑같다고 함)
                    child.disabled = True
                    child.label = "모집종료"
                    child.style = discord.ButtonStyle.grey
                await self.response.edit(view=self)  # 바꾼 내역으로 내용 최신화

        button_view = ButtonPaginator(how_many)
        await interaction.response.send_message(view=button_view, embed=button_view.embed)
        button_view.response = await interaction.original_message()  # 타임아웃 시 기능 추가하기 위해서 해당 줄 삽입
        await button_view.wait()  # 타임아웃 되거나 인원 다 찼으면 함수 종료함
        return

    @app_commands.command(name='골라줘', description='쉼표로 구분된 선택지 중 하나를 아리가 골라줍니다.')
    @app_commands.describe(user_input='요소들 사이는 쉼표로 구분하세요.')
    async def ari_selection(self, interaction: Interaction, *, user_input: str) -> None:
        temp = user_input.split(',')

        for i, j in enumerate(temp):
            temp[i] = j.strip()
        for i in ['자살', '죽기', '자살하기', '자살한다']:  # 부정적 문구 추가된 경우 전부 삭제해버림
            while i in temp:
                temp.remove(i)

        if not temp:
            temp = ['❤']

        class SelectionEmbed(discord.Embed):
            def __init__(self):
                super(SelectionEmbed, self).__init__()
                self.title = f"{random.choice(temp)}"
                self.color = 0x0000FF
                self.set_author(name=f"🎲 {interaction.user.display_name}님 대신 골라드립니다.")
                self.add_field(name="다음 선택지들 중 선택됨", value='\n'.join(str(s) for s in temp))

        embed = SelectionEmbed()
        await interaction.response.send_message(embed=embed)
        return

    # @app_commands.command(name='투표', description='투표를 생성합니다.')
    # @app_commands.describe(how_many='투표 항목을 몇 개 생성하실건가요? (최대 6개)')
    # async def vote(self, interaction: Interaction, how_many: int) -> None:
    #     if how_many > 6:
    #         await interaction.response.send_message("투표 항목은 최대 6개 입니다.\n다시 실행해주세요.", ephemeral=True)
    #         return
    #
    #     class VoteItem(discord.ui.Modal, title='투표항목'):
    #         def __init__(self, number_of_items: int):
    #             super().__init__()
    #             self.vote_items = [discord.ui.Select(custom_id='time_selection',
    #                                                  placeholder='투표 시간을 선택하세요.',
    #                                                  options=[discord.SelectOption(label='1분', value='1'),
    #                                                           discord.SelectOption(label='5분', value='5'),
    #                                                           discord.SelectOption(label='10분', value='10'),
    #                                                           discord.SelectOption(label='30분', value='30')])]
    #             for i in range(1, number_of_items + 1):
    #                 self.vote_items.append(discord.ui.TextInput(label=f"항목 {i}", placeholder='투표 항목을 입력하세요..'))
    #             for i in self.vote_items:
    #                 self.add_item(i)
    #             self.inner = self.VoteButton(number_of_items)
    #
    #         async def on_submit(self, interaction: Interaction) -> None:
    #             await interaction.response.send_message("성공")
    #
    #         async def on_error(self, interaction: Interaction, error: Exception) -> None:
    #             await interaction.response.send_message(f"오류 발생\n```{type(error).__name__} - {error}```")
    #
    #     await interaction.response.send_modal(VoteItem(how_many))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DefaultCommands(bot))
