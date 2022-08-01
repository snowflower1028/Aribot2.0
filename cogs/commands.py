import discord
import datetime
import logging
import random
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
        await interaction.response.send_message(f"안녕, {interaction.user.name}")

    @app_commands.command(name="프로필", description='유저의 프로필을 불러옵니다.')
    @app_commands.describe(member='어떤 유저의 프로필을 보고 싶으신가요?')
    async def show_profile(self, interaction: Interaction, member: discord.Member) -> None:
        try:
            embed = discord.Embed(title=member.nick, description='{}'.format(member), color=0x1F75FE)
            embed.set_image(url=member.avatar)
            today = discord.utils.utcnow() - datetime.timedelta(hours=9)  # 오늘 날짜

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
        class DisplayEmbed(discord.Embed):
            def __init__(self, i, member_list):
                super(DisplayEmbed, self).__init__()
                self.title = f"{interaction.user.display_name}님이 선착순 {how_many}명을 모집합니다!"
                self.description = f"{reason}\n`{how_many - i}명 남음`"
                self.add_field(name="당첨자", value=member_list)
                self.color = 0x00FF00

        class ButtonPaginator(discord.ui.View):
            def __init__(self, max_number):
                self.max_number = max_number
                self.number = 0
                self.who_pressed = ''
                self.who_pressed_list = []
                self.embed = DisplayEmbed(0, '아직 아무도 누르지 않았어요')
                self.response = None
                super(ButtonPaginator, self).__init__(timeout=30)

            @discord.ui.button(label='저요!', style=discord.ButtonStyle.blurple, disabled=False)
            async def press_this_button(self, interaction: Interaction, button: discord.ui.Button) -> None:
                self.number += 1
                if interaction.user.id in self.who_pressed_list:
                    await interaction.response.send_message("😢 한 번만 참여할 수 있습니다.", ephemeral=True)
                else:
                    self.who_pressed += f'{str(self.number)}. {interaction.user.mention}'
                    self.who_pressed_list.append(interaction.user.id)
                    if self.number >= self.max_number:
                        button.disabled = True
                        button.label = "모집 종료!"
                        button.style = discord.ButtonStyle.grey
                        self.stop()
                    else:
                        self.who_pressed += '\n'
                    self.embed = DisplayEmbed(self.number, self.who_pressed)
                    await interaction.response.edit_message(embed=self.embed, view=self)

            async def on_timeout(self) -> None:
                for child in self.children:
                    child.disabled = True
                    child.label = "모집종료"
                    child.style = discord.ButtonStyle.grey
                await self.response.edit(view=self)

        button_view = ButtonPaginator(how_many)
        await interaction.response.send_message(view=button_view, embed=button_view.embed)
        button_view.response = await interaction.original_message()
        await button_view.wait()
        return

    @app_commands.command(name='골라줘', description='쉼표로 구분된 선택지 중 하나를 아리가 골라줍니다.')
    @app_commands.describe(user_input='요소들 사이는 쉼표로 구분하세요.')
    async def ari_selection(self, interaction: Interaction, *, user_input: str) -> None:
        temp = user_input.split(',')
        for i in ['자살', '죽기', '자살하기', '자살한다']:
            while i in temp:
                temp.remove(i)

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


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DefaultCommands(bot))
