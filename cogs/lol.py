import re
import requests
from bs4 import BeautifulSoup
import discord
from discord.ext import commands
from discord import app_commands
from urllib import parse


def parse_fow_data(html: str) -> dict:
    soup = BeautifulSoup(html, 'html.parser')
    data = {}

    # 먼저 상세 페이지(프로필 영역)가 있는지 확인
    profile_div = soup.find("div", class_="profile")
    if not profile_div:
        # 프로필 영역이 없으므로 검색 결과 페이지일 가능성이 있습니다.
        result_link = soup.find("a", class_="linkbox")
        if result_link and result_link.has_attr("href"):
            first_url = "https://www.fow.lol" + result_link["href"]
            headers = {'User-Agent': 'Mozilla/5.0'}
            try:
                response = requests.get(first_url, headers=headers)
                response.raise_for_status()
                # 재귀적으로 상세 페이지 HTML을 파싱
                return parse_fow_data(response.text)
            except Exception as e:
                return {"fullname": "N/A", "name": "N/A", "level": "N/A",
                        "solo_rank": {}, "flex_rank": {}, "most_played": [], "recent_games": []}
        else:
            # 검색 결과가 없으면 빈 데이터를 반환
            return {"fullname": "N/A", "name": "N/A", "level": "N/A",
                    "solo_rank": {}, "flex_rank": {}, "most_played": [], "recent_games": []}

    # 프로필 정보 추출 (프로필 이미지, 소환사 이름, 레벨 등)
    profile_div = soup.find("div", class_="profile")
    if profile_div:
        # 프로필 이미지 (thumbnail 용)
        profile_img_tag = profile_div.find("img")
        if profile_img_tag and profile_img_tag.get("src"):
            profile_image = profile_img_tag["src"]
            if profile_image.startswith("//"):
                profile_image = "https:" + profile_image
            data["profile_image"] = profile_image
        else:
            data["profile_image"] = None

        data["fullname"] = profile_div.get("data-fullname", "N/A")
        level_div = profile_div.find("div", class_="fbtn lv")
        if level_div:
            level_text = level_div.get_text(strip=True)
            if "레벨:" in level_text:
                data["level"] = level_text.split("레벨:")[-1].strip()
            else:
                data["level"] = level_text
        else:
            data["level"] = "N/A"
    else:
        data["profile_image"] = None
        data["fullname"] = data["level"] = "N/A"

    # 리그 정보 추출 (솔로 랭크와 자유 랭크)
    league_boxes = soup.find_all("div", class_="league_box")
    data["solo_rank"] = {}
    data["flex_rank"] = {}
    for box in league_boxes:
        box_text = box.get_text(" ", strip=True)
        if "개인/2인전" in box_text:
            tier_span = box.find("span", class_=re.compile(r'kda_'))
            data["solo_rank"]["tier"] = tier_span.get_text(strip=True) if tier_span else "N/A"
            lp_match = re.search(r'(\d+)\s*LP', box_text)
            data["solo_rank"]["lp"] = lp_match.group(1) if lp_match else "N/A"
            record_match = re.search(r'(\d+)전\s+(\d+)승\s+(\d+)패\(\s([\d\.]+)%\s\)', box_text)
            if record_match:
                data["solo_rank"]["games"] = record_match.group(1)
                data["solo_rank"]["wins"] = record_match.group(2)
                data["solo_rank"]["losses"] = record_match.group(3)
                data["solo_rank"]["winrate"] = record_match.group(4) + "%"
            else:
                data["solo_rank"]["games"] = data["solo_rank"]["wins"] = data["solo_rank"]["losses"] = data["solo_rank"]["winrate"] = "N/A"
            # 랭킹 정보 (랭킹 순위와 퍼센트)
            ranking_a = box.find("a", href=re.compile(r'/ranking#'))
            if ranking_a:
                ranking_text = ranking_a.get_text(" ", strip=True)
                ranking_match = re.search(r'랭킹\s*([\d,]+)위', ranking_text)
                data["solo_rank"]["ranking"] = ranking_match.group(1) if ranking_match else "N/A"
                ranking_span = ranking_a.find("span")
                if ranking_span:
                    rp_match = re.search(r'\(\s*([\d\.]+)%\s*\)', ranking_span.get_text())
                    data["solo_rank"]["ranking_percentage"] = rp_match.group(1) + "%" if rp_match else "N/A"
                else:
                    data["solo_rank"]["ranking_percentage"] = "N/A"
            else:
                data["solo_rank"]["ranking"] = data["solo_rank"]["ranking_percentage"] = "N/A"
        elif "자유 5대5 대전" in box_text:
            tier_span = box.find("span", class_=re.compile(r'kda_'))
            data["flex_rank"]["tier"] = tier_span.get_text(strip=True) if tier_span else "N/A"
            # ← 자유랭크 LP 추가 추출
            lp_match = re.search(r'(\d+)\s*LP', box_text)
            data["flex_rank"]["lp"] = lp_match.group(1) if lp_match else "N/A"
            record_match = re.search(r'(\d+)전\s+(\d+)승\s+(\d+)패\(\s([\d\.]+)%\s\)', box_text)
            if record_match:
                data["flex_rank"]["games"] = record_match.group(1)
                data["flex_rank"]["wins"] = record_match.group(2)
                data["flex_rank"]["losses"] = record_match.group(3)
                data["flex_rank"]["winrate"] = record_match.group(4) + "%"
            else:
                data["flex_rank"]["games"] = data["flex_rank"]["wins"] = data["flex_rank"]["losses"] = data["flex_rank"]["winrate"] = "N/A"
            ranking_a = box.find("a", href=re.compile(r'/ranking#'))
            if ranking_a:
                ranking_text = ranking_a.get_text(" ", strip=True)
                ranking_match = re.search(r'랭킹\s*([\d,]+)위', ranking_text)
                data["flex_rank"]["ranking"] = ranking_match.group(1) if ranking_match else "N/A"
                ranking_span = ranking_a.find("span")
                if ranking_span:
                    rp_match = re.search(r'\(\s*([\d\.]+)%\s*\)', ranking_span.get_text())
                    data["flex_rank"]["ranking_percentage"] = rp_match.group(1) + "%" if rp_match else "N/A"
                else:
                    data["flex_rank"]["ranking_percentage"] = "N/A"
            else:
                data["flex_rank"]["ranking"] = data["flex_rank"]["ranking_percentage"] = "N/A"

    # 주요 챔피언 정보 추출: game_summary_champ 내부 정보를 이용
    champions = []
    champ_summary_div = soup.find("div", class_="game_summary_champ")
    if champ_summary_div:
        # 각 챔피언의 정보는 display:table 로 구성된 DIV들에 들어있습니다.
        rows = champ_summary_div.find_all("div", style=lambda s: s and "display:table;" in s)
        for row in rows:
            cells = row.find_all("div", style=lambda s: s and "display:table-cell" in s)
            if len(cells) >= 2:
                champ_img = cells[0].find("img")
                champ_name = champ_img["alt"] if champ_img and champ_img.has_attr("alt") else "N/A"
                text = cells[1].get_text(" ", strip=True)
                # 예: "징크스 60% | 3.05 | 10 게임"
                m = re.search(r'(\d+)%\s*\|\s*([\d\.]+)\s*\|\s*(\d+)\s*게임', text)
                if m:
                    win_rate = m.group(1).rjust(3) + "%"
                    kda_val = m.group(2).rjust(4)
                    games_val = m.group(3).rjust(3)
                else:
                    win_rate = kda_val = games_val = "N/A"
                champions.append({
                    "champion": champ_name,
                    "win_rate": win_rate,
                    "kda": kda_val,
                    "games": games_val
                })
        data["most_played"] = champions
    else:
        data["most_played"] = []

    # 최근 5게임 정보 추출 (게임 리스트는 <div class="game_list"> 아래에 있음)
    data["recent_games"] = []
    game_list_div = soup.find("div", class_="game_list")
    if game_list_div:
        # 게임 정보는 class "game win" 또는 "game loss"인 div들에 있음
        game_divs = game_list_div.find_all("div", class_=re.compile(r'^game (win|loss)'))
        for game in game_divs[:5]:
            game_data = {}
            # 챔피언 정보: 첫번째 <div> 내의 <img> alt 속성
            first_div = game.find("div")
            if first_div:
                img = first_div.find("img", alt=True)
                game_data["champion"] = img.get("alt") if img else "N/A"
            else:
                game_data["champion"] = "N/A"
            # 결과: win or loss (클래스 정보 이용)
            classes = game.get("class", [])
            if "win" in classes:
                game_data["result"] = "🔵승리"
            elif "loss" in classes:
                game_data["result"] = "🔴패배"
            elif "draw" in classes:
                game_data["result"] = "🟡다시"
            else:
                game_data["result"] = "N/A"
            # KDA: tipsy 속성이 "KDA"인 요소
            kda_div = game.find(lambda tag: tag.has_attr("tipsy") and tag["tipsy"] == "KDA")
            game_data["kda"] = kda_div.get_text(strip=True) if kda_div else "N/A"
            # 킬 관여율: tipsy에 "킬 관여율"이 포함된 요소
            kp_div = game.find(lambda tag: tag.has_attr("tipsy") and "킬 관여율" in tag["tipsy"])
            game_data["kill_participation"] = kp_div.get_text(strip=True) if kp_div else "N/A"
            data["recent_games"].append(game_data)

    return data


def create_embed_from_fow_data(data: dict) -> discord.Embed:
    tier_colour = {
        "랭크": 0xFFFFFF,
        "IR": 0x7D7D7D,
        "BR": 0x805C4E,
        "SI": 0x5F6E71,
        "GO": 0xBFA96D,
        "PL": 0x87C2BC,
        "DI": 0xA9F0EF,
        "MA": 0xC188D5,
        "GR": 0xEC5D63,
        "CH": 0xFFFF00
    }  # 임베드 색 지정하려고 넣은 딕셔너리

    solo = data.get("solo_rank", {})
    flex = data.get("flex_rank", {})
    embed = discord.Embed(title=f"{data.get('fullname', '소환사')}", color=tier_colour[solo.get('tier', '랭크')[0:2]])
    embed.add_field(name=f"레벨{data.get('level', 'N/A')}", value="", inline=False)
    solo_text = (f"티어: {solo.get('tier', 'N/A')} ({solo.get('lp', 'N/A')} LP)\n"
                 f"랭킹: {solo.get('ranking', 'N/A')}위 ({solo.get('ranking_percentage', 'N/A')})\n"
                 f"전적: {solo.get('wins', 'N/A')}승 {solo.get('losses', 'N/A')}패 ({solo.get('winrate', 'N/A')})")
    flex_text = (f"티어: {flex.get('tier', 'N/A')} ({flex.get('lp', 'N/A')} LP)\n"
                 f"랭킹: {flex.get('ranking', 'N/A')}위 ({flex.get('ranking_percentage', 'N/A')})\n"
                 f"전적: {flex.get('wins', 'N/A')}승 {flex.get('losses', 'N/A')}패 ({flex.get('winrate', 'N/A')})")
    embed.add_field(name="솔로 랭크", value=solo_text, inline=True)
    embed.add_field(name="자유 랭크", value=flex_text, inline=True)

    # 주요 챔피언 정보 (game_summary_champ 기준)
    # 주요 챔피언 정보를 표 형식으로 정렬 (이름을 기준으로 좌측 정렬)
    champs = data.get("most_played", [])
    if champs:
        max_name_length = max(len(champ["champion"]) for champ in champs)
        champ_lines = []
        for champ in champs:
            name = champ.get("champion", "N/A").ljust(max_name_length, '　')
            line = f"{name.replace(' ', '　')} | {champ.get('games', 'N/A')}게임 | 승률 {champ.get('win_rate', 'N/A')} | KDA {champ.get('kda', 'N/A')}"
            champ_lines.append(line)
        embed.add_field(name="Most 3 챔피언", value="```" + "\n".join(champ_lines) + "```", inline=False)
    else:
        embed.add_field(name="Most 3 챔피언", value="데이터 없음", inline=False)

    # 최근 게임 정보
    games = data.get("recent_games", [])
    if games:
        max_name_length = max(len(game["champion"]) for game in games)
        game_lines = []
        for game in games:
            name = game.get("champion", "N/A").ljust(max_name_length, '　')
            game_lines.append(
                f"{name.replace(' ', '　')} | {game.get('result', 'N/A')} | KDA: {game.get('kda', 'N/A')} | 킬 관여율: {game.get('kill_participation', 'N/A')}")
        embed.add_field(name="최근 게임", value="```" + "\n".join(game_lines) + "```", inline=False)
    else:
        embed.add_field(name="최근 게임", value="데이터 없음", inline=False)

    # 프로필 이미지가 있으면 embed의 thumbnail로 ddragon 링크로 설정
    if data.get("profile_image"):
        m = re.search(r'/profile/(\d{1,4})\.png', data["profile_image"])
        if m:
            icon_number = m.group(1)
            new_thumb = f"https://ddragon.leagueoflegends.com/cdn/15.3.1/img/profileicon/{icon_number}.png"
            embed.set_thumbnail(url=new_thumb)
        else:
            embed.set_thumbnail(url=data["profile_image"])

    return embed


def create_fow_button(data: dict) -> discord.ui.View:
    """
    소환사의 fow 검색 결과 페이지로 이동하는 URL 버튼을 생성합니다.
    canonical URL 형식은 "https://www.fow.lol/find/kr/<소환사이름-지역>" 입니다.
    """
    view = discord.ui.View()
    fullname = data.get("fullname", "N/A")
    if fullname != "N/A":
        # '#' 문자를 '-'로 변환하여 URL 생성
        search_url_fow = f"https://www.fow.lol/find/kr/{parse.quote(fullname.replace('#', '-'))}"
        search_url_opgg = f"https://www.op.gg/summoners/kr/{parse.quote(fullname.replace('#', '-'))}"
    else:
        search_url_fow = "https://www.fow.lol"
        search_url_opgg = f"https://www.op.gg"
    button_fow = discord.ui.Button(label="FOW 검색 결과 보기", url=search_url_fow)
    button_opgg = discord.ui.Button(label="OP.GG 검색 결과 보기", url=search_url_opgg)
    view.add_item(button_fow)
    view.add_item(button_opgg)
    return view


class FOWLolCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="롤", description="소환사의 롤 전적을 검색합니다.")
    @app_commands.describe(summoner='검색할 소환사 이름과 태그를 입력합니다. 예시: hide on bush#KR1')
    async def lolstats(self, interaction: discord.Interaction, summoner: str):
        await interaction.response.defer()  # 응답 지연 처리
        url = f"https://www.fow.lol/find/kr/{summoner.replace('#', '-')}"
        try:
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            html = response.text
            data = parse_fow_data(html)
            embed = create_embed_from_fow_data(data)
            view = create_fow_button(data)
        except Exception as e:
            await interaction.followup.send(f"소환사 데이터를 불러올 수 없습니다: {e}")
            return
        await interaction.followup.send(embed=embed, view=view)


async def setup(bot: commands.Bot):
    await bot.add_cog(FOWLolCog(bot))
