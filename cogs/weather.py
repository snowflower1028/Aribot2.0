import discord
import logging
import os
import traceback
import requests
from typing import List
from datetime import datetime, timezone, timedelta
from discord import app_commands, Interaction
from discord.ext import commands
from discord.ui import Item
from urllib.parse import unquote

# 로거 설정
logger = logging.getLogger(__name__)
TEST_GUILD = discord.Object(667808218910556161)
DATA_GO_KR_KEY = unquote(os.environ['DATA_GO_KR_KEY'])


class WeatherCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="날씨", description='선택한 지역의 날씨를 보여줍니다.')
    async def weather_forecast(self, interaction: Interaction) -> None:
        area_code = {"서울": [60, 127],
                     "대전": [67, 100],
                     "대구": [89, 90],
                     "울산": [102, 84],
                     "광주": [58, 74],
                     "부산": [98, 76]
                     }
        base_date = datetime.now(tz=timezone(timedelta(hours=9))).strftime('%Y%m%d')
        base_time = datetime.now(tz=timezone(timedelta(hours=9))).strftime('%H00')

        def weather_parser(target_date, target_time) -> None:
            url = 'http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0'
            params = {'serviceKey': DATA_GO_KR_KEY,
                      'pageNo': '1',
                      'numOfRows': '1',
                      'dataType': 'JSON',
                      'base_date': target_date,
                      'base_time': target_time
                      }
            logger.info("Retrieving new weather data from DATA.go.kr")

            try:
                req = requests.get(url, params=params)
            except IndexError as e:
                pass

        pass

