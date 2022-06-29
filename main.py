import asyncio, aiohttp, discord
from typing import Optional, Literal
from discord.ext import commands, tasks
from discord import app_commands, Interaction, Intents
#  from keep_alive import keep_alive

TOKEN = '***REMOVED***'
MY_GUILD = discord.Object(id=667808218910556161)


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
        print('Running background task...')

    async def on_ready(self):
        print("Logged in as " + self.user.name)
        print("Discord.py version: " + discord.__version__)
        print("----------------------------")
        print("Online on {} servers\n".format(len(self.guilds)))
        await self.tree.sync()


bot = Bot()


@bot.command()
@commands.guild_only()
async def sync(ctx: commands.Context, guilds: commands.Greedy[discord.Object], spec: Optional[Literal["~", "*", "^"]] = None) -> None:
    temp = await bot.is_owner(ctx.author)
    if temp:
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
    else:
        return


bot.run(TOKEN)
