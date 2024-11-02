import discord
import logging
import random
import traceback
from typing import List, Optional
from datetime import datetime, timezone, timedelta
from discord import app_commands, Interaction
from discord.ext import commands
from discord.ui import Item

# 로거 설정
logger = logging.getLogger(__name__)

TEST_GUILD = discord.Object(667808218910556161)


class DefaultCommands(commands.Cog):
    def __init__(self, bot: commands.bot) -> None:
        self.bot = bot

    @app_commands.command(name="안녕", description='안녕!')
    async def hello_kor(self, interaction: Interaction) -> None:
        message_content = f"안녕, {interaction.user.mention}!"
        if interaction.user.id == 304976992435044352:
            message_content = f"안녕, {interaction.user.mention}! 잘 지내고 있어?\n" \
                              f"지금 한국 시간은 `{datetime.now(timezone(timedelta(hours=9))).strftime('%m월 %d일 %H시 %M분')}`이야~\n"
        server_count = sum(1 for i in self.bot.guilds)
        server_time = datetime.now(timezone.utc)
        await interaction.response.send_message(f"{message_content}\n"
                                                f"`API 레이턴시 {round(self.bot.latency * 1000)}ms, "
                                                f"Gateway 레이턴시 [측정중]sec"
                                                f", 연결된 서버 {server_count}개`")
        message_sent = await interaction.original_response()
        ping = message_sent.created_at - server_time
        print(ping.microseconds)
        await message_sent.edit(content=f"{message_content}\n"
                                        f"`Gateway 레이턴시 {round(self.bot.latency * 1000)}ms, "
                                        f"API 레이턴시 {ping.seconds}sec {str(ping.microseconds)[:3]}ms, "
                                        f"연결된 서버 {server_count}개`")
        return

    @app_commands.command(name="프로필", description='유저의 프로필을 불러옵니다.')
    @app_commands.describe(member='어떤 유저의 프로필을 보고 싶으신가요?')
    async def show_profile(self, interaction: Interaction, member: Optional[discord.Member] = None) -> None:
        flags = {"active_developer": "`활성개발자`",
                 "bot_http_interaction": "`보안연결봇`",
                 "bug_hunter": "`버그헌터 레벨1`",
                 "bug_hunter_level_2": "`버그헌터 레벨2`",
                 "discord_certified_moderator": "`디스코드 인증 관리자`",
                 "early_supporter": "`초기서포터`",
                 "early_verified_bot_developer": "`초기인증개발자`",
                 "hypesquad": "`Hypesquad`",
                 "hypesquad_balance": "`Balance팀`",
                 "hypesquad_bravery": "`Bravery팀`",
                 "hypesquad_brilliance": "`Brilliance팀`",
                 "partner": "`디스코드 파트너`",
                 "spammer": "`악성유저`",
                 "staff": "`디스코드 스태프`",
                 "system": "`디스코드 시스템`",
                 "verified_bot": "`인증된 봇`",
                 "booster": "서버 부스터"
                 }
        today = discord.utils.utcnow() - timedelta(hours=9)  # 오늘 날짜
        if member is None:  # Set the target to interaction executioner when member is empty
            member = interaction.user

        class ProfileEmbed(discord.Embed):
            def __init__(self, embed_data: dict):
                super().__init__(title=f"{embed_data['name']}")
                self.add_field(name=embed_data['glob_id'], value=','.join([flags[key] for key in embed_data['pub_flag'] if key in flags]), inline=False)
                self.add_field(name="계정생성일", value=f"{embed_data['account_birth']}\n`가입한지 {embed_data['time_from_birth'].days}일 째`", inline=True)
                self.add_field(name="서버참가일", value=f"{embed_data['guild_joined']}\n`함께한지 {embed_data['time_from_join'].days}일 째`", inline=True)
                self.set_image(url=embed_data['dis_avatar_url'])
                self.color = embed_data['color']

        class ProfileView(discord.ui.View):
            def __init__(self, embed, embed_data):
                super().__init__()
                self.embed = embed
                self.embed_data = embed_data

            @discord.ui.button(label="서버 아바타", style=discord.ButtonStyle.primary)
            async def avatar_button(self, interaction: Interaction, button: discord.ui.Button):
                self.embed.set_image(url=self.embed_data['dis_avatar_url'])
                await interaction.response.edit_message(embed=self.embed, view=self)

            @discord.ui.button(label="계정 아바타", style=discord.ButtonStyle.secondary)
            async def display_avatar_button(self, interaction: Interaction, button: discord.ui.Button):
                self.embed.set_image(url=self.embed_data['avatar_url'])
                await interaction.response.edit_message(embed=self.embed, view=self)

            async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
                for child in self.children:  # 모든 버튼에 대해서 다음 실행
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey
                await self.response.edit(view=self)  # 바꾼 내역으로 내용 최신화

        try:
            fetched_user_data = {'account_birth': member.created_at.strftime('%Y-%m-%d %H:%M'),
                                 'time_from_birth': today - member.created_at,
                                 'guild_joined': member.joined_at.strftime('%Y-%m-%d %H:%M'),
                                 'time_from_join': today - member.joined_at,
                                 'avatar_url': member.avatar,
                                 'dis_avatar_url': member.display_avatar,
                                 'name': member.display_name,
                                 'real_name': member.name,
                                 'glob_id': member.global_name,
                                 'pub_flag': [item[0] for item in member.public_flags if item[1] is True],
                                 'color': discord.Color.random()
                                 }
            try:
                user = await self.bot.fetch_user(member.id)
                fetched_user_data['color'] = user.accent_color
                if member.premium_since:
                    fetched_user_data['pub_flag'].append("booster")
            except Exception:
                pass

            embed = ProfileEmbed(fetched_user_data)
            view = ProfileView(embed, fetched_user_data)
            await interaction.response.send_message(embed=embed, view=view)

            return
        except Exception as e:
            logger.error(f"{type(e).__name__} - {e}")
            await interaction.response.send_message(f"***오류 발생!***\n```{type(e).__name__} - {e}```")

    @app_commands.command(name="선착순", description="30초 이내에 버튼을 누른 선착순 N명을 표시합니다.")
    @app_commands.describe(how_many='몇 명을 모집하고 싶으신가요?', reason='무엇을 위해 모집하나요?')
    async def who_comes_first(self, interaction: Interaction, how_many: int, reason: str) -> None:
        # 임베드 생성, 현재 인원과 확인 누른 명단을 입력받음.
        class DisplayEmbed(discord.Embed):
            def __init__(self, i, member_list):
                super(DisplayEmbed, self).__init__()
                self.title = f"{interaction.user.display_name}님이 선착순 {how_many}명을 모집합니다!"
                self.description = f"{reason}\n`{how_many - i}명 남음`"
                self.add_field(name="당첨자", value=member_list)
                self.color = 0x00FF00

        # 버튼 포함된 뷰 생성, 최대 몇 명 까지인지 입력 받음.
        class ButtonPaginator(discord.ui.View):
            def __init__(self, max_number):
                self.max_number = max_number
                self.number = 0  # 현재 누른 사람의 수
                self.who_pressed = ''  # 현재 누른 사람(닉네임)의 명단을 저장할 문자열
                self.who_pressed_list = []  # 현재 누른 사람(id)의 명단을 저장할 리스트 (중복 확인하기 위한 용도)
                self.embed = DisplayEmbed(0, '아직 아무도 누르지 않았어요')  # 처음에는 아무도 누르지 않았다고 표시
                self.response = None  # 타임아웃 된 이후에 작동하게 하기 위한 인스턴스
                super(ButtonPaginator, self).__init__(timeout=30)

            @discord.ui.button(label='저요!', style=discord.ButtonStyle.blurple, disabled=False)  # 버튼 생성
            async def press_this_button(self, interaction: Interaction, button: discord.ui.Button) -> None:
                if interaction.user.id in self.who_pressed_list:  # 만약 누른 사람이 누른 적 있다면 경고 출력
                    await interaction.response.send_message("😢 한 번만 참여할 수 있습니다.", ephemeral=True)
                else:  # 아니라면 문자열과 명단에 각 닉네임과 id를 저장
                    self.number += 1  # 버튼 눌리면 누른 사람 수 증가
                    self.who_pressed += f'{str(self.number)}. {interaction.user.mention}'
                    self.who_pressed_list.append(interaction.user.id)
                    if self.number >= self.max_number:  # 만약 이 사람 포함해서 최대 인원 넘으면 버튼 비활성화 후 중단
                        button.disabled = True
                        button.label = "모집 종료!"
                        button.style = discord.ButtonStyle.grey
                        self.stop()
                    else:  # 최대 인원 아래라면 문자열 마지막에 줄바꿈 추가
                        self.who_pressed += '\n'
                    self.embed = DisplayEmbed(self.number, self.who_pressed)  # 임베드를 현재 명단으로 내용 바꾼 것으로 바꿈
                    await interaction.response.edit_message(embed=self.embed, view=self)  # 버튼 및 임베드 변경 내용 최신화

            async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
                for child in self.children:  # 모든 버튼에 대해서 다음 실행 (셀렉션 메뉴 만들 때도 똑같다고 함)
                    child.disabled = True
                    child.label = "모집종료"
                    child.style = discord.ButtonStyle.grey
                await self.response.edit(view=self)  # 바꾼 내역으로 내용 최신화

        button_view = ButtonPaginator(how_many)
        await interaction.response.send_message(view=button_view, embed=button_view.embed)
        button_view.response = await interaction.original_response()  # 타임아웃 시 기능 추가하기 위해서 해당 줄 삽입
        await button_view.wait()  # 타임아웃 되거나 인원 다 찼으면 함수 종료함
        return

    @app_commands.command(name='골라줘', description='쉼표로 구분된 선택지 중 하나를 아리가 골라줍니다.')
    @app_commands.describe(user_input='요소들 사이는 쉼표로 구분하세요.')
    async def ari_selection(self, interaction: Interaction, *, user_input: str) -> None:
        temp = user_input.split(',')

        for i, j in enumerate(temp):
            temp[i] = j.strip()
        for i in ['자살', '죽기', '자살하기', '자살한다']:  # 부정적 문구 추가된 경우 전부 삭제해버림
            while i in temp:
                temp.remove(i)

        if not temp:
            temp = ['❤']

        class SelectionEmbed(discord.Embed):
            def __init__(self):
                super(SelectionEmbed, self).__init__()
                self.title = f"{random.choice(temp)}"
                self.color = 0x0000FF
                self.set_author(name=f"🎲 {interaction.user.display_name}님 대신 골라드립니다.")
                self.add_field(name="다음 선택지들 중 선택됨", value='\n'.join(str(s) for s in temp))

        embed = SelectionEmbed()
        await interaction.response.send_message(embed=embed)
        return

    @app_commands.command(name='투표', description='투표를 생성합니다.')
    async def vote(self, interaction: Interaction) -> None:
        vote_variables = {'how_many': 0,
                          'how_long': 0,
                          'is_secret': 0}

        # 버튼이 실제로 동작하는 방법을 지정함.
        class VoteButton(discord.ui.Button['VoteView']):
            def __init__(self, item_number):
                super().__init__(style=discord.ButtonStyle.blurple, label=f"{item_number}")
                self.item_number = item_number

            async def callback(self, interaction: Interaction):
                assert self.view is not None
                view: VoteView = self.view

                if interaction.user.id in view.voted_user:
                    content = "투표는 한 번만 가능합니다!"
                else:
                    view.vote_res[self.item_number][0] += 1
                    view.vote_res[self.item_number][1].append(interaction.user.display_name)
                    view.voted_user.append(interaction.user.id)
                    content = f"투표가 완료되었습니다.\n`투표자: {interaction.user.display_name}, 투표항목: {self.item_number}번`"
                    view.vote_embed.vote_update(view.vote_res)
                await interaction.response.send_message(content=content, ephemeral=True)
                await view.response.edit(view=view, embed=view.vote_embed)

        # 버튼들이 포함된 뷰를 생성함.
        class VoteView(discord.ui.View):
            children: List[VoteButton]
            voted_user = []  # 투표 한 사람인지 확인용, id 저장
            vote_res = {}  # 딕셔너리의 0번은 해당 항목에 투표 한 사람 수 1번은 투표 한 사람의 id

            def __init__(self, item_number: int, item_value_list: List, time: int, is_secret: int):
                super().__init__(timeout=time*60)
                for i in range(1, item_number + 1):
                    self.add_item(VoteButton(i))
                for i in range(1, vote_variables['how_many'] + 1):
                    self.vote_res[i] = [0, []]  # [투표한 인원, [투표한 사람 id]]
                self.item_value_list = item_value_list
                self.is_secret = is_secret
                self.vote_embed = VoteEmbed(self.item_value_list, self.vote_res, self.is_secret, time)
                self.response = None

            async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
                for child in self.children:
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey
                self.vote_embed.on_vote_finish(self.vote_res)
                await self.response.edit(view=self, embed=self.vote_embed)  # 바꾼 내역으로 내용 최신화

        # 임베드 틀
        class VoteEmbed(discord.Embed):
            def __init__(self, item_value_list: List, vote_res, is_secret, time):
                super().__init__()
                self.title = f"{interaction.user.display_name}님의 투표"
                self.color = 0x0047AB
                self.set_thumbnail(url="https://cdn.discordapp.com/attachments/667808218910556167/1006238315319656478/clipart1040414.png")
                self.is_secret = is_secret
                self.item_value_list = item_value_list
                on_until = datetime.now() + timedelta(minutes=time)
                if is_secret:
                    temp = f"**투표종류:** 비밀투표\n**투표종료:** {discord.utils.format_dt(on_until, 'f')}, {discord.utils.format_dt(on_until, 'R')}\n\n**투표항목:**\n"
                else:
                    temp = f"**투표종류:** 공개투표\n**투표종료:** {discord.utils.format_dt(on_until, 'f')}, {discord.utils.format_dt(on_until, 'R')}\n\n**투표항목:**\n"
                self.description = temp + '\n'.join(f"{i+1}번: {s}" for i, s in enumerate(item_value_list))
                self.vote_update(vote_res)

            def vote_update(self, vote_res):
                self.clear_fields()
                if self.is_secret:
                    for key in vote_res:
                        content = "비밀투표"
                        self.add_field(name=f"{key}번: {vote_res[key][0]}명", value=content, inline=True)
                else:
                    for key in vote_res:
                        if not vote_res[key][1]:
                            content = "```-```"
                        else:
                            content = "```" + '\n'.join(s for s in vote_res[key][1]) + "```"
                        self.add_field(name=f"{key}번: {vote_res[key][0]}명", value=content, inline=True)

            def on_vote_finish(self, vote_res):
                winners = []
                for key in vote_res:
                    if winners is [] and vote_res[key][0] != 0:
                        winners.append(key)
                    elif vote_res[key][0] != 0:
                        if not winners:
                            winners.append(key)
                        else:
                            if vote_res[key][0] > vote_res[winners[0]][0]:
                                winners = [key]
                            elif vote_res[key][0] == vote_res[winners[0]][0]:
                                winners.append(key)
                if not winners:
                    self.add_field(name="투표종료!", value="투표에 참여한 사람이 없습니다.", inline=False)
                else:
                    content = "최다득표:\n**" + '\n'.join(f"{str(s)}번: {self.item_value_list[s-1]}" for s in winners) + "**"
                    self.add_field(name="투표종료!", value=content, inline=False)

        class VoteItem(discord.ui.Modal, title='투표항목'):
            def __init__(self):
                super().__init__()
                self.number_of_items = vote_variables['how_many']

                self.vote_items = []
                for i in range(1, self.number_of_items + 1):
                    self.vote_items.append(discord.ui.TextInput(label=f"항목 {i}", placeholder='투표 항목을 입력하세요..'))
                for i in self.vote_items:
                    self.add_item(i)

            async def on_submit(self, interaction: Interaction) -> None:
                item_value_list = []
                for i in self.vote_items:
                    item_value_list.append(i.value)

                view = VoteView(self.number_of_items, item_value_list, vote_variables['how_long'], vote_variables['is_secret'])
                await interaction.response.send_message(view=view, embed=view.vote_embed)
                view.response = await interaction.original_response()

            async def on_error(self, interaction: Interaction, error: Exception) -> None:
                await interaction.response.send_message(f"오류 발생\n```{type(error).__name__} - {error}```")
                traceback.print_tb(error.__traceback__)

        # 처음에 비밀투표, 투표시간, 투표 개수 정하는 드롭다운메뉴 만들기
        class HowMany(discord.ui.Select['InitialSelectionView']):
            def __init__(self):
                options = [discord.SelectOption(label='1개', value='1'),
                           discord.SelectOption(label='2개', value='2'),
                           discord.SelectOption(label='3개', value='3'),
                           discord.SelectOption(label='4개', value='4'),
                           discord.SelectOption(label='5개', value='5')]
                super().__init__(custom_id='how_many',
                                 placeholder='투표 항목 개수를 정하세요',
                                 min_values=1,
                                 max_values=1,
                                 options=options)

            async def callback(self, interaction: Interaction):
                vote_variables['how_many'] = int(self.values[0])
                await interaction.response.send_message(f"투표 항목 {self.values[0]}개: 선택 완료되었습니다.", ephemeral=True)

        class HowLong(discord.ui.Select['InitialSelectionView']):
            def __init__(self):
                options = [discord.SelectOption(label='1분', value='1'),
                           discord.SelectOption(label='5분', value='5'),
                           discord.SelectOption(label='10분', value='10'),
                           discord.SelectOption(label='30분', value='30')]
                super().__init__(custom_id='time_selection',
                                 placeholder='투표 시간을 선택하세요.',
                                 min_values=1,
                                 max_values=1,
                                 options=options)

            async def callback(self, interaction: Interaction):
                vote_variables['how_long'] = int(self.values[0])
                await interaction.response.send_message(f"투표 시간 {self.values[0]}분: 선택 완료되었습니다.", ephemeral=True)

        class SecretOrOpen(discord.ui.Select['InitialSelectionView']):
            def __init__(self):
                options = [discord.SelectOption(label='비밀투표', value='1'),
                           discord.SelectOption(label='공개투표', value='0')]
                super().__init__(custom_id='is_secret',
                                 placeholder='비밀투표 여부를 선택하세요.',
                                 min_values=1,
                                 max_values=1,
                                 options=options)

            async def callback(self, interaction: Interaction):
                vote_variables['is_secret'] = int(self.values[0])
                if vote_variables['is_secret']:
                    await interaction.response.send_message("투표 형식 비밀투표: 선택 완료되었습니다.", ephemeral=True)
                else:
                    await interaction.response.send_message("투표 형식 공개투표: 선택 완료되었습니다.", ephemeral=True)

        class SelectionDone(discord.ui.Button['InitialSelectionView']):
            def __init__(self):
                super(SelectionDone, self).__init__(style=discord.ButtonStyle.blurple, label="선택 완료")

            async def callback(self, interaction: Interaction):
                await interaction.response.send_modal(VoteItem())

        class InitialSelectionView(discord.ui.View):
            def __init__(self):
                item_list = [HowMany(), HowLong(), SecretOrOpen(), SelectionDone()]
                super().__init__()
                for i in item_list:
                    self.add_item(i)

            async def on_error(self, interaction: Interaction, error: Exception, item) -> None:
                await interaction.response.send_message(f"Error occurred at {item}\n```{type(error).__name__} - {error}```")
                traceback.print_tb(error.__traceback__)

        await interaction.response.send_message(view=InitialSelectionView(), ephemeral=True)

    @app_commands.command(name="청소", description="사용자가 보낸 메시지를 일괄 삭제합니다.")
    @app_commands.checks.bot_has_permissions(send_messages=True, manage_messages=True)
    @app_commands.describe(amount="해당 개수 만큼의 메세지 중 사용자가 보낸 메세지를 삭제합니다.")
    async def clear_message(self, interaction: Interaction, amount: app_commands.Range[int, 1, 100] = 1):
        class AllMessagePurgeBtn(discord.ui.Button):
            def __init__(self):
                super(AllMessagePurgeBtn, self).__init__(label='⚠모든 메세지 삭제⚠', style=discord.ButtonStyle.red)

            async def callback(self, interaction: Interaction):
                assert self.view is not None
                view: AdminPurgingView = self.view

                await interaction.response.defer(thinking=True)
                await interaction.channel.purge(limit=amount,
                                                before=interaction.created_at,
                                                reason=f"관리자 {interaction.user}님의 요청으로 {amount}개의 메시지를 삭제합니다.")
                await interaction.followup.send(f"`{amount}`개의 메세지를 {interaction.user.mention}님의 관리자 권한으로 삭제.", ephemeral=False)

                for child in self.view.children:  # 모든 버튼에 대해서 다음 실행
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey
                await view.response.edit(view=self)  # 바꾼 내역으로 내용 최신화

        class MyMessagePurgeBtn(discord.ui.Button):
            def __init__(self):
                super(MyMessagePurgeBtn, self).__init__(label='내 메세지만 삭제', style=discord.ButtonStyle.primary)

            async def callback(self, interaction: Interaction):
                assert self.view is not None
                view: AdminPurgingView = self.view

                await interaction.response.defer(thinking=True)
                deleted = await interaction.channel.purge(limit=amount,
                                                          check=lambda m: m.author == interaction.user,
                                                          before=interaction.created_at,
                                                          reason=f"{interaction.user}님의 요청으로 {amount}개의 메시지를 삭제합니다.")
                await interaction.followup.send(
                    f"`{amount}`개의 메세지 중 `{len(deleted)}`개의 {interaction.user.mention}님이 보낸 메시지를 삭제했습니다.", ephemeral=True)

                for child in self.view.children:  # 모든 버튼에 대해서 다음 실행
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey
                await view.response.edit(view=view)  # 바꾼 내역으로 내용 최신화

        class AdminPurgingView(discord.ui.View):
            def __init__(self):
                super(AdminPurgingView, self).__init__()
                self.add_item(MyMessagePurgeBtn())
                self.add_item(AllMessagePurgeBtn())
                self.timeout = 60
                self.response = None

            async def on_timeout(self) -> None:  # 타임 아웃 된 경우 실행됨
                for child in self.children:  # 모든 버튼에 대해서 다음 실행
                    child.disabled = True
                    child.style = discord.ButtonStyle.grey
                await self.response.edit(view=view)  # 바꾼 내역으로 내용 최신화

        if interaction.permissions.manage_messages:
            view = AdminPurgingView()
            await interaction.response.send_message("메세지 관리 권한이 감지되었습니다. 본인이 보내지 않은 메세지도 삭제하겠습니까?", view=view, ephemeral=True)
            view.response = await interaction.original_response()
            return

        else:   # 관리자 권한이 없을 경우 자신의 메세지만 지울 수 있음
            await interaction.response.defer(thinking=True)
            deleted = await interaction.channel.purge(limit=amount,
                                                      check=lambda m: m.author == interaction.user,
                                                      before=interaction.created_at,
                                                      reason=f"{interaction.user}님의 요청으로 {amount}개의 메시지를 삭제합니다.")
            await interaction.followup.send(f"`{amount}`개의 메세지 중 `{len(deleted)}`개의 {interaction.user.mention}님이 보낸 메시지를 삭제했습니다.", ephemeral=True)
            return

    @clear_message.error  # 청소 명령어의 에러 핸들러, 권한 문제들에 대해서 해결함
    async def clear_message_error(self, interaction: Interaction, error: Exception):
        if isinstance(error, commands.MissingRequiredArgument):
            await interaction.response.send_message("청소할 메시지 개수를 입력해주세요.", ephemeral=True)
        elif isinstance(error, commands.BadArgument):
            await interaction.response.send_message("청소할 메시지 개수는 1 이상 100이하의 정수여야 합니다.", ephemeral=True)
        elif isinstance(error, commands.BotMissingPermissions):
            await interaction.response.send_message("봇에게 메시지를 보내거나 메시지를 삭제할 권한이 필요합니다.", ephemeral=True)
        else:
            await interaction.response.send_message(f"Error occurred\n```{type(error).__name__} - {error}```")
            traceback.print_tb(error.__traceback__)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DefaultCommands(bot))
