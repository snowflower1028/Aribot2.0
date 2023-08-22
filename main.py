import asyncio, aiohttp, discord, logging, os
from typing import Optional, Literal
from discord.ext import commands, tasks
from discord import Intents

TOKEN = os.environ['TOKEN']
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
        self.help_command = None
        self.initial_extensions = [
            'cogs.commands',
            'cogs.searchers',
            'cogs.loa'
        ]

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        for ext in self.initial_extensions:
            await self.load_extension(ext)

    async def close(self):
        await super().close()
        await self.session.close()

    @tasks.loop(minutes=10)
    async def background_task(self):
        logger.info('Running background task...')
        await self.change_presence(activity=discord.CustomActivity(name=f"{len(self.guilds)}개 서버에서 함께해요!"))

    async def on_ready(self):
        print("Logged in as " + self.user.name)
        print("Discord.py version: " + discord.__version__)
        print("----------------------------")
        print("Online on {} servers\n".format(len(self.guilds)))
        await self.tree.sync()
        self.background_task.start()


bot = Bot()


@bot.command(name='sync')
@commands.is_owner()
async def sync(ctx: commands.Context, spec: Optional[Literal["here", "copy", "del"]] = None) -> None:
    if spec == "here":
        synced = await ctx.bot.tree.sync(guild=ctx.guild)
    elif spec == "copy":
        ctx.bot.tree.copy_global_to(guild=ctx.guild)
        synced = await ctx.bot.tree.sync(guild=ctx.guild)
    elif spec == "del":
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


@bot.command(name='reload')
@commands.is_owner()
async def cog_reload(ctx: commands.Context, *, cog: str):
    try:
        await bot.unload_extension(f"cogs.{cog}")
        await bot.load_extension(f"cogs.{cog}")
    except Exception as e:
        await ctx.send(f"**로딩 중 오류 발생**\n```{type(e).__name__} - {e}```")
        logger.warning(f"Cog reloading failed: {type(e).__name__} - {e}")
    else:
        await ctx.send(f"Cog reloaded successfully: cogs.{cog} has been reloaded")
        logger.info(f"Cog reloaded successfully: cogs.{cog} has been reloaded")
    finally:
        return


@bot.command(name='server')
@commands.is_owner()
async def server_count(ctx: commands.Context) -> None:
    try:
        await ctx.send(f"현재 {len(bot.guilds)}개의 서버에서 온라인")
    except Exception as e:
        await ctx.send(f"**서버 카운트 중 오류 발생**\n```{type(e).__name__} - {e}```")
        logger.warning(f"Server count failed: {type(e).__name__} - {e}")
    finally:
        return

bot.run(TOKEN)  # 봇 실행
