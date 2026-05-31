import discord
from discord.ext import commands
from discord import app_commands

from utils import db
from utils.graphs import (
    make_participation_chart,
    make_leaderboard_chart,
    make_genre_chart,
    make_activity_chart,
)

ACCENT = 0x5865F2
GREEN = 0x57F287
GOLD = 0xFFD700
ERROR = 0xED4245
PURPLE = 0x9B59B6


class Analytics(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="analytics", description="Full movie night analytics dashboard with graphs")
    async def analytics(self, interaction: discord.Interaction):
        await interaction.response.defer()

        stats = await db.get_total_stats()
        participation = await db.get_participation_trend(limit=8)
        sessions_history = await db.get_session_history(limit=8)
        genres = await db.get_genre_stats()

        view = discord.ui.LayoutView()

        header = discord.ui.Container(accent_colour=GREEN)
        header.add_item(discord.ui.TextDisplay(
            content=(
                "# 📊 Movie Night Analytics\n"
                "-# Your server's complete movie night breakdown\n"
                f"## Stats Overview\n"
                f"🎬 **{stats['sessions']}** movie nights held\n"
                f"🗳️ **{stats['total_votes']}** total votes cast\n"
                f"👥 **{stats['unique_voters']}** unique voters\n"
                f"🎞️ **{stats['total_suggestions']}** movies suggested\n"
                f"🏆 **Most Popular:** {stats['most_popular']}"
            )
        ))
        view.add_item(header)

        participation_file = make_participation_chart(participation)
        participation_container = discord.ui.Container(accent_colour=ACCENT)
        participation_container.add_item(discord.ui.TextDisplay(content="## 👥 Participation Per Session"))
        participation_container.add_item(discord.ui.MediaGallery(
            discord.MediaGalleryItem(media=participation_file)
        ))
        view.add_item(participation_container)

        genre_file = make_genre_chart(genres)
        genre_container = discord.ui.Container(accent_colour=PURPLE)
        genre_container.add_item(discord.ui.TextDisplay(content="## 🎭 Genre Preferences"))
        genre_container.add_item(discord.ui.MediaGallery(
            discord.MediaGalleryItem(media=genre_file)
        ))
        view.add_item(genre_container)

        await interaction.followup.send(
            view=view,
            files=[participation_file, genre_file],
        )

    @app_commands.command(name="leaderboard", description="Top voters leaderboard with chart")
    async def leaderboard(self, interaction: discord.Interaction):
        await interaction.response.defer()

        voters = await db.get_leaderboard(limit=10)
        chart_file = make_leaderboard_chart(voters)

        view = discord.ui.LayoutView()

        header = discord.ui.Container(accent_colour=GOLD)
        header.add_item(discord.ui.TextDisplay(
            content="# 🏆 Voter Leaderboard\n-# The most active movie night participants"
        ))
        view.add_item(header)

        if voters:
            medals = ["🥇", "🥈", "🥉"]
            lines = []
            for i, (name, count) in enumerate(voters):
                badge = medals[i] if i < 3 else f"**{i+1}.**"
                lines.append(f"{badge} **{name}** — {count} vote{'s' if count != 1 else ''}")

            rankings = discord.ui.Container(accent_colour=ACCENT)
            rankings.add_item(discord.ui.TextDisplay(content="\n".join(lines)))
            view.add_item(rankings)
        else:
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="No votes recorded yet. Use `/vote` to get on the board!"),
                accent_colour=ACCENT,
            ))

        chart_container = discord.ui.Container(accent_colour=GOLD)
        chart_container.add_item(discord.ui.MediaGallery(
            discord.MediaGalleryItem(media=chart_file)
        ))
        view.add_item(chart_container)

        await interaction.followup.send(view=view, files=[chart_file])

    @app_commands.command(name="history", description="View past movie night winners and session data")
    async def history(self, interaction: discord.Interaction):
        await interaction.response.defer()

        sessions = await db.get_session_history(limit=10)
        activity_file = make_activity_chart(sessions)

        view = discord.ui.LayoutView()

        header = discord.ui.Container(accent_colour=ACCENT)
        header.add_item(discord.ui.TextDisplay(
            content="# 🎬 Movie Night History\n-# All recorded movie night sessions"
        ))
        view.add_item(header)

        if sessions:
            import datetime
            lines = []
            for movie_title, total_votes, participant_count, genre, held_at in sessions:
                try:
                    date = datetime.datetime.fromisoformat(held_at).strftime("%b %d, %Y")
                except Exception:
                    date = "Unknown date"
                genre_tag = f"[{genre}] " if genre else ""
                lines.append(
                    f"🏆 **{movie_title}** {genre_tag}\n"
                    f"-# 📅 {date} · 🗳️ {total_votes} votes · 👥 {participant_count} participants"
                )

            sessions_container = discord.ui.Container(accent_colour=GOLD)
            sessions_container.add_item(discord.ui.TextDisplay(content="\n\n".join(lines)))
            view.add_item(sessions_container)
        else:
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="No movie nights recorded yet. Use `/pick` to hold your first one!"),
                accent_colour=ACCENT,
            ))

        chart_container = discord.ui.Container(accent_colour=GREEN)
        chart_container.add_item(discord.ui.TextDisplay(content="## 📈 Voting Activity Over Time"))
        chart_container.add_item(discord.ui.MediaGallery(
            discord.MediaGalleryItem(media=activity_file)
        ))
        view.add_item(chart_container)

        await interaction.followup.send(view=view, files=[activity_file])

    @app_commands.command(name="mystats", description="See your personal movie night stats")
    async def mystats(self, interaction: discord.Interaction):
        await interaction.response.defer()
        user_id = str(interaction.user.id)

        import aiosqlite
        from utils.db import DB_FILE

        async with aiosqlite.connect(DB_FILE) as db_conn:
            async with db_conn.execute(
                "SELECT COUNT(*), COUNT(DISTINCT movie_id) FROM user_votes WHERE user_id = ?", (user_id,)
            ) as cur:
                row = await cur.fetchone()
            total_votes, unique_movies = row if row else (0, 0)

            async with db_conn.execute(
                "SELECT movie_title, voted_at FROM user_votes WHERE user_id = ? ORDER BY voted_at DESC LIMIT 5",
                (user_id,),
            ) as cur:
                recent = await cur.fetchall()

            async with db_conn.execute(
                "SELECT COUNT(*) FROM suggestions WHERE user_id = ?", (user_id,)
            ) as cur:
                row = await cur.fetchone()
            suggestions_count = row[0] if row else 0

            async with db_conn.execute(
                "SELECT COUNT(DISTINCT user_id) FROM user_votes"
            ) as cur:
                total_users = (await cur.fetchone())[0]

            async with db_conn.execute(
                """
                SELECT rank FROM (
                    SELECT user_id, RANK() OVER (ORDER BY COUNT(*) DESC) as rank
                    FROM user_votes GROUP BY user_id
                ) WHERE user_id = ?
                """,
                (user_id,),
            ) as cur:
                rank_row = await cur.fetchone()
            rank = rank_row[0] if rank_row else None

        import datetime

        view = discord.ui.LayoutView()
        container = discord.ui.Container(accent_colour=ACCENT)
        container.add_item(discord.ui.TextDisplay(
            content=(
                f"## 📊 Your Movie Night Stats\n"
                f"**{interaction.user.display_name}**\n\n"
                f"🗳️ **{total_votes}** total votes cast\n"
                f"🎬 **{unique_movies}** unique movies voted for\n"
                f"💡 **{suggestions_count}** movies suggested\n"
                + (f"🏅 Ranked **#{rank}** out of {total_users} voters\n" if rank else "")
            )
        ))

        if recent:
            container.add_item(discord.ui.Separator())
            lines = []
            for movie_title, voted_at in recent:
                try:
                    date = datetime.datetime.fromisoformat(voted_at).strftime("%b %d")
                except Exception:
                    date = "?"
                lines.append(f"· **{movie_title}** — {date}")
            container.add_item(discord.ui.TextDisplay(
                content="**Recent Votes:**\n" + "\n".join(lines)
            ))

        view.add_item(container)
        await interaction.followup.send(view=view, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Analytics(bot))
