import requests
import asyncio
from urllib.parse import unquote
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
import discord, datetime
from discord import app_commands, Interaction
from discord.ext import commands

GOOGLE_API_KEY = '***REMOVED***'


class SearchCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="이미지", description='구글에서 이미지 검색 결과를 가져옵니다.')
    @app_commands.guilds(discord.Object(id=667808218910556161))
    @app_commands.describe(content='검색 할 내용을 입력하세요')
    async def google_image_seach(self, interaction: Interaction, content: str):
        try:
            service = build("customsearch", "v1", developerKey=GOOGLE_API_KEY)
            res = service.cse().list(q=content, cx='88848cdb00483839c', num=10, searchType='image', safe='active').execute()['items']
        except Exception as e:
            await interaction.response.send_message(f'이미지 검색에 실패하였습니다\n```{e}```')
            return

        num = 0
        max_page = len(res) - 1

        def embed_setting(i):
            e = discord.Embed()
            e.add_field(name=res[i]['title'], value=f"[➡ 내용 보러가기]({res[i]['image']['contextLink']})")
            e.set_image(url=res[i]['link'])
            e.set_author(name=f"📷 {content}에 대한 이미지 검색 결과")
            e.set_footer(text=f"{max_page}개 검색 결과 중 {num+1}번째")
            return e

        def check(r, u):
            return msg.id == r.message.id and u != self.bot.user and r.emoji in ['➡', '⬅', '🇽'] and u == interaction.user

        try:
            if res is None:
                raise Exception('검색 결과를 받아오는데 실패하였습니다.')
            elif not res:
                raise Exception('검색 결과가 없습니다.')

            embed = embed_setting(num)
            await interaction.response.send_message(embed=embed)

            msg = await interaction.original_message()
            await msg.add_reaction('🇽')
            await msg.add_reaction('⬅')
            await msg.add_reaction('➡')

            while True:
                try:
                    reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
                except asyncio.TimeoutError:
                    await msg.remove_reaction(emoji='🇽', member=self.bot.user)
                    await msg.remove_reaction(emoji='⬅', member=self.bot.user)
                    await msg.remove_reaction(emoji='➡', member=self.bot.user)
                    return
                else:
                    if user != self.bot.user:
                        await msg.remove_reaction(emoji=reaction.emoji, member=user)
                    if reaction.emoji == '➡':
                        if num != max_page:
                            num += 1
                    if reaction.emoji == '⬅':
                        if num != 0:
                            num -= 1
                    if reaction.emoji == '🇽':
                        await msg.delete()
                        return
                    await msg.edit(embed=embed_setting(num))
        except Exception as e:
            embed = discord.Embed(title='이미지 검색에 실패하였습니다.', description='오류 발생\n```{}```'.format(e))
            await interaction.response.send_message(embed=embed)
            return

    @app_commands.command(name='코로나19', description='코로나19 확진자 정보를 불러옵니다.')
    async def covid19search(self, interaction: Interaction):
        pass


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SearchCommands(bot))

