import discord
from discord import app_commands, Interaction
from discord.ext import commands


class BotMain(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="hello")
    @app_commands.guilds(discord.Object(id=667808218910556161))
    async def hellocog(self, interaction: Interaction) -> None:
        await interaction.response.send_message("Hello!")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(BotMain(bot))

