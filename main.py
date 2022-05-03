import asyncio, aiohttp, discord
from discord.ext import commands, tasks
from discord import app_commands, Interaction, Intents

TOKEN = '***REMOVED***'


class Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="테스트",
                         intents=Intents.default())
        self.owner_id = 341194400879083522
        self.initial_extensions = [
            'cogs.commands',
            'cogs.searchers'
        ]

    async def setup_hook(self):
        self.background_task.start()
        self.session = aiohttp.ClientSession()
        for ext in self.initial_extensions:
            await self.load_extension(ext)

    async def close(self):
        await super().close()
        await self.session.close()

    @tasks.loop(minutes=10)
    async def background_task(self):
        print('Running background task...')

    async def on_ready(self):
        print("Logged in as " + self.user.name)
        print("Discord.py version: " + discord.__version__)
        print("----------------------------")
        print("Online on {} servers\n".format(len(self.guilds)))
        await self.tree.sync(guild=discord.Object(id=667808218910556161))


bot = Bot()


@bot.tree.context_menu(name='테스트', guild=discord.Object(id=667808218910556161))
async def context_test(interaction: Interaction, message: discord.Message):
    await interaction.response.send_message(f"Testing! {message}")


bot.run(TOKEN)
