import discord
import logging
import traceback
import csv
import os
from typing import List
from discord import app_commands, Interaction
from discord.ext import commands

# 로거 설정
logger = logging.getLogger(__name__)
logger.setLevel(level=logging.INFO)
formatter = logging.Formatter('[%(asctime)s][%(levelname)s|%(filename)s:%(lineno)s] >> %(message)s')
ch = logging.StreamHandler()
ch.setFormatter(formatter)
logger.addHandler(ch)

TEST_GUILD = discord.Object(667808218910556161)


class RoleGiver(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    def role_reader(self, guild_id: int):
        with open('data/roledata.csv', newline='') as csvFile:
            rdr = csv.reader(csvFile, quoting=csv.QUOTE_NONNUMERIC, delimiter=' ')
            for row in rdr:
                if row[0] == guild_id:
                    return row
                else:
                    return None

    def role_writer(self, guild_id: int, role_id: int):
        with open('data/roledata.csv', newline='') as csvFile:
            rdr = csv.reader(csvFile, quoting=csv.QUOTE_NONNUMERIC, delimiter=' ')
            full_data = []
            for row in rdr:
                full_data.append(row)
            for index, row in enumerate(full_data):
                if row[0] == guild_id:
                    full_data[index] = row.append(role_id)
                    break
            writer = csv.writer(csvFile, quoting=csv.QUOTE_NONNUMERIC, delimiter=' ')
            for row in full_data:
                pass

    @app_commands.command(name='역할선택', description='서버에서 설정한 역할 중 하나를 선택해 부여받습니다.')
    async def role_giver(self, interaction: Interaction, member: discord.Member):
        pass


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RoleGiver(bot))
