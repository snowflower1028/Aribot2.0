import discord, datetime
from discord import app_commands, Interaction
from discord.ext import commands


class DefaultCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="안녕", description='안녕!')
    @app_commands.guilds(discord.Object(id=667808218910556161))
    async def hello_kor(self, interaction: Interaction) -> None:
        await interaction.response.send_message(f"안녕, {interaction.user.nick}!")

    @app_commands.command(name="프로필", description='유저의 프로필을 불러옵니다.')
    @app_commands.guilds(discord.Object(id=667808218910556161))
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
        except Exception as e:
            print(e)

    @app_commands.command(name='reload')
    @app_commands.guilds(discord.Object(id=667808218910556161))
    async def reload_cog_function(self, interaction: Interaction, cog: str) -> None:
        async with self.bot:
            await self.bot.reload_extension(cog)
        await interaction.response.send_message("Reloaded extension")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DefaultCommands(bot))
