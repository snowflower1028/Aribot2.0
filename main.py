import asyncio, aiohttp, discord, logging
from typing import Optional, Literal
from discord.ext import commands, tasks
from discord import app_commands, Interaction, Intents
#  from keep_alive import keep_alive

TOKEN = '***REMOVED***'
MY_GUILD = discord.Object(id=667808218910556161)

# 로거 설정
logger = logging.getLogger(__name__)
logger.setLevel(level=logging.INFO)
formatter = logging.Formatter('[%(asctime)s][%(levelname)s|%(filename)s:%(lineno)s] >> %(message)s')
ch = logging.StreamHandler()
ch.setFormatter(formatter)
logger.addHandler(ch)


class Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=commands.when_mentioned_or('아리야 '),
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
        logger.info('Running background task...')

    async def on_ready(self):
        print("Logged in as " + self.user.name)
        print("Discord.py version: " + discord.__version__)
        print("----------------------------")
        print("Online on {} servers\n".format(len(self.guilds)))
        await self.tree.sync()

    @commands.command(name='동기화', hidden=True)
    @commands.is_owner()
    @commands.guild_only()
    async def sync(self, ctx: commands.Context, guilds: commands.Greedy[discord.Object],
                   spec: Optional[Literal["~", "*", "^"]] = None) -> None:
        if not guilds:
            if spec == "~":
                synced = await ctx.bot.tree.sync(guild=ctx.guild)
            elif spec == "*":
                ctx.bot.tree.copy_global_to(guild=ctx.guild)
                synced = await ctx.bot.tree.sync(guild=ctx.guild)
            elif spec == "^":
                ctx.bot.tree.clear_commands(guild=ctx.guild)
                await ctx.bot.tree.sync(guild=ctx.guild)
                synced = []
            else:
                synced = await ctx.bot.tree.sync()

            await ctx.send(
                f"Synced {len(synced)} commands {'globally' if spec is None else 'to the current guild.'}"
            )
            logger.info(f"Synced {len(synced)} commands {'globally' if spec is None else 'to the guild.'}")
            return

        ret = 0
        for guild in guilds:
            try:
                await ctx.bot.tree.sync(guild=guild)
            except discord.HTTPException:
                pass
            else:
                ret += 1

        await ctx.send(f"Synced the tree to {ret}/{len(guilds)}.")

    @commands.command(name='리로드', hidden=True)
    @commands.is_owner()
    @commands.guild_only()
    async def cog_reload(self, ctx, *, cog: str):
        try:
            await self.unload_extension(f"cogs.{cog}")
            await self.load_extension(f"cogs.{cog}")
        except Exception as e:
            await ctx.send(f"**로딩 중 오류 발생**\n```{type(e).__name__} - {e}```")
            logger.warning(f"Cog reloading failed: {type(e).__name__} - {e}")
        else:
            await ctx.send(f"**Cog 리로드 성공**")
            logger.info(f"Cog reloaded successfully: cogs.{cog} has been reloaded")


bot = Bot()
bot.run(TOKEN)
