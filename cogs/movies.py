import io
import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
from PIL import Image

from utils import db, tmdb

ACCENT = 0x5865F2
GOLD = 0xFFD700
SUCCESS = 0x57F287
ERROR = 0xED4245
MOVIE_COLOR = 0xFF6B35


def _movie_container(movie: dict, index: int | None = None, show_poster: bool = False) -> discord.ui.Container:
    title = movie.get("title", "Unknown")
    rating = movie.get("vote_average", 0)
    release = movie.get("release_date", "Unknown")
    overview = movie.get("overview", "No overview available.")
    if len(overview) > 120:
        overview = overview[:117] + "…"

    stars = tmdb.star_rating(rating)
    prefix = f"### {index}. {title}" if index else f"### {title}"

    container = discord.ui.Container(accent_colour=MOVIE_COLOR)
    container.add_item(discord.ui.TextDisplay(
        content=f"{prefix}\n-# {stars} **{rating:.1f}/10** · 📅 {release}\n{overview}"
    ))

    if movie.get("poster_path") and show_poster:
        poster = tmdb.poster_url(movie["poster_path"])
        container.add_item(discord.ui.MediaGallery(
            discord.MediaGalleryItem(media=discord.UnfurledMediaItem(url=poster))
        ))

    container.add_item(discord.ui.ActionRow(
        discord.ui.Button(
            label="View on TMDb",
            style=discord.ButtonStyle.link,
            url=tmdb.movie_page_url(movie["id"]),
            emoji="🎬",
        )
    ))
    return container


class Movies(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="suggest", description="Suggest movies by genre for tonight's movie night")
    @app_commands.describe(genre="Pick a genre to suggest movies from")
    @app_commands.choices(genre=[
        app_commands.Choice(name=v, value=k)
        for k, v in tmdb.GENRES.items()
    ])
    async def suggest(self, interaction: discord.Interaction, genre: app_commands.Choice[int]):
        await interaction.response.defer()

        already_suggested = await db.fetch_movies_suggested_today()
        raw = await tmdb.fetch_movies_by_genre(genre.value, limit=10)
        movies = [m for m in raw if str(m["id"]) not in already_suggested][:3]

        if not movies:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## ❌ No New Movies\nAll **{genre.name}** movies were already suggested today. Try a different genre!"),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = discord.ui.LayoutView()
        header = discord.ui.Container(
            discord.ui.TextDisplay(
                content=f"## 🎬 Movie Night Suggestions\n**Genre:** {genre.name} · **{len(movies)} films** added to the voting pool"
            ),
            accent_colour=MOVIE_COLOR,
        )
        view.add_item(header)

        poster_images: list[Image.Image] = []
        poster_url_ref = None

        for i, movie in enumerate(movies, 1):
            title = movie.get("title", "Unknown")
            rating = movie.get("vote_average", 0)
            release = movie.get("release_date", "Unknown")
            overview = movie.get("overview", "No overview available.")
            if len(overview) > 130:
                overview = overview[:127] + "…"

            stars = tmdb.star_rating(rating)
            container = discord.ui.Container(accent_colour=ACCENT)
            container.add_item(discord.ui.TextDisplay(
                content=f"### {i}. {title}\n-# {stars} **{rating:.1f}/10** · 📅 {release}\n{overview}"
            ))
            container.add_item(discord.ui.ActionRow(
                discord.ui.Button(
                    label="View on TMDb",
                    style=discord.ButtonStyle.link,
                    url=tmdb.movie_page_url(movie["id"]),
                    emoji="🎬",
                )
            ))
            view.add_item(container)

            poster_url_ref = tmdb.poster_url(movie.get("poster_path"))
            if poster_url_ref:
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(poster_url_ref, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                            if resp.status == 200:
                                data = await resp.read()
                                poster_images.append(Image.open(io.BytesIO(data)).convert("RGB"))
                except Exception:
                    pass

            await db.add_movie(
                str(movie["id"]), title, poster_url_ref, genre.name,
                suggested_by=str(interaction.user.id),
            )
            await db.log_suggestion(
                str(interaction.user.id), interaction.user.display_name,
                str(movie["id"]), title, genre.name,
            )

        if poster_images:
            try:
                widths = [img.width for img in poster_images]
                height = max(img.height for img in poster_images)
                target_h = 300
                resized = []
                for img in poster_images:
                    ratio = target_h / img.height
                    resized.append(img.resize((int(img.width * ratio), target_h), Image.LANCZOS))

                total_w = sum(img.width for img in resized)
                composite = Image.new("RGB", (total_w, target_h), (30, 31, 34))
                x = 0
                for img in resized:
                    composite.paste(img, (x, 0))
                    x += img.width

                buf = io.BytesIO()
                composite.save(buf, format="JPEG", quality=90)
                buf.seek(0)
                file = discord.File(fp=buf, filename="suggestions.jpg")

                gallery_container = discord.ui.Container(accent_colour=MOVIE_COLOR)
                gallery_container.add_item(discord.ui.MediaGallery(
                    discord.MediaGalleryItem(media=file)
                ))
                view.add_item(gallery_container)

                footer = discord.ui.Container(
                    discord.ui.TextDisplay(content=f"-# Use `/vote <title>` to cast your vote · `/pick` to draw a winner"),
                    accent_colour=ACCENT,
                )
                view.add_item(footer)
                await interaction.followup.send(view=view, file=file)
                return
            except Exception:
                pass

        footer = discord.ui.Container(
            discord.ui.TextDisplay(content=f"-# Use `/vote <title>` to cast your vote · `/pick` to draw a winner"),
            accent_colour=ACCENT,
        )
        view.add_item(footer)
        await interaction.followup.send(view=view)

    @app_commands.command(name="vote", description="Vote for a suggested movie")
    @app_commands.describe(title="The movie title to vote for")
    async def vote(self, interaction: discord.Interaction, title: str):
        real_title, votes, already = await db.vote_movie(
            title, str(interaction.user.id), interaction.user.display_name
        )

        view = discord.ui.LayoutView()

        if real_title is None:
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## ❌ Not Found\n**{title}** isn't in the current suggestion list. Use `/list` to see what's available."),
                accent_colour=ERROR,
            ))
            await interaction.response.send_message(view=view, ephemeral=True)
            return

        if already:
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## ⚠️ Already Voted\nYou already voted for **{real_title}**. One vote per person per movie!"),
                accent_colour=0xFEE75C,
            ))
            await interaction.response.send_message(view=view, ephemeral=True)
            return

        view.add_item(discord.ui.Container(
            discord.ui.TextDisplay(
                content=f"## ✅ Vote Recorded!\n**{real_title}** now has **{votes}** vote{'s' if votes != 1 else ''}.\n-# Thanks for voting, {interaction.user.display_name}!"
            ),
            accent_colour=SUCCESS,
        ))
        await interaction.response.send_message(view=view)

    @app_commands.command(name="list", description="List all suggested movies ranked by votes")
    async def list_movies(self, interaction: discord.Interaction):
        movies = await db.list_movies()

        view = discord.ui.LayoutView()

        if not movies:
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="## 📭 No Suggestions Yet\nUse `/suggest` to add movies to tonight's list!"),
                accent_colour=ACCENT,
            ))
            await interaction.response.send_message(view=view, ephemeral=True)
            return

        medals = ["🥇", "🥈", "🥉"]
        lines = []
        for i, (title, votes, poster) in enumerate(movies):
            badge = medals[i] if i < 3 else f"**{i+1}.**"
            bar_len = min(10, votes)
            bar = "█" * bar_len + "░" * (10 - bar_len)
            lines.append(f"{badge} **{title}**\n-# `{bar}` {votes} vote{'s' if votes != 1 else ''}")

        container = discord.ui.Container(accent_colour=ACCENT)
        container.add_item(discord.ui.TextDisplay(
            content=f"## 🎥 Current Suggestions\n{len(movies)} movie{'s' if len(movies) != 1 else ''} in the pool"
        ))
        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay(content="\n".join(lines)))
        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay(content="-# `/vote <title>` to vote · `/pick` to draw a winner"))
        view.add_item(container)
        await interaction.response.send_message(view=view)

    @app_commands.command(name="pick", description="Draw the winner from the top-voted movies")
    async def pick(self, interaction: discord.Interaction):
        await interaction.response.defer()
        movie = await db.pick_movie()

        view = discord.ui.LayoutView()

        if not movie:
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="## 📭 Nothing to Pick\nAdd movies first with `/suggest`."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        movie_id, title, votes, poster, genre = movie
        details = await tmdb.fetch_movie_details(movie_id)

        await db.record_session(movie_id, title, votes, genre)

        if details:
            runtime = tmdb.format_runtime(details.get("runtime"))
            rating = details.get("vote_average", 0)
            stars = tmdb.star_rating(rating)
            overview = details.get("overview", "")
            if len(overview) > 200:
                overview = overview[:197] + "…"
            release = details.get("release_date", "Unknown")
            tagline = details.get("tagline", "")
            genres = ", ".join(g["name"] for g in details.get("genres", [])[:3])
            cast = details.get("credits", {}).get("cast", [])
            top_cast = ", ".join(c["name"] for c in cast[:4]) if cast else "Unknown"

            header = discord.ui.Container(accent_colour=GOLD)
            header.add_item(discord.ui.TextDisplay(
                content=f"# 🏆 Tonight's Movie\n## {title}\n-# *{tagline}*" if tagline else f"# 🏆 Tonight's Movie\n## {title}"
            ))
            view.add_item(header)

            info = discord.ui.Container(accent_colour=MOVIE_COLOR)
            info.add_item(discord.ui.TextDisplay(
                content=(
                    f"{stars} **{rating:.1f}/10** · ⏱️ {runtime} · 📅 {release}\n"
                    f"🎭 {genres}\n"
                    f"🎬 **Cast:** {top_cast}\n\n"
                    f"{overview}"
                )
            ))
            if details.get("poster_path"):
                info.add_item(discord.ui.MediaGallery(
                    discord.MediaGalleryItem(
                        media=discord.UnfurledMediaItem(url=tmdb.poster_url(details["poster_path"]))
                    )
                ))
            info.add_item(discord.ui.ActionRow(
                discord.ui.Button(
                    label="View on TMDb",
                    style=discord.ButtonStyle.link,
                    url=tmdb.movie_page_url(movie_id),
                    emoji="🎬",
                )
            ))
            view.add_item(info)
        else:
            header = discord.ui.Container(accent_colour=GOLD)
            header.add_item(discord.ui.TextDisplay(content=f"# 🏆 Tonight's Movie\n## {title}"))
            if poster:
                header.add_item(discord.ui.MediaGallery(
                    discord.MediaGalleryItem(media=discord.UnfurledMediaItem(url=poster))
                ))
            view.add_item(header)

        footer = discord.ui.Container(accent_colour=SUCCESS)
        footer.add_item(discord.ui.TextDisplay(
            content=f"🗳️ Won with **{votes}** vote{'s' if votes != 1 else ''} · Session logged to analytics"
        ))
        view.add_item(footer)
        await interaction.followup.send(view=view)

    @app_commands.command(name="reset", description="Clear all suggestions and votes (admin only)")
    @app_commands.default_permissions(manage_guild=True)
    async def reset(self, interaction: discord.Interaction):
        view = discord.ui.LayoutView()
        await db.reset_movies()
        view.add_item(discord.ui.Container(
            discord.ui.TextDisplay(
                content="## 🔄 List Reset\nAll suggestions and votes have been cleared. Ready for a fresh movie night!\n-# Use `/suggest` to start adding movies."
            ),
            accent_colour=ACCENT,
        ))
        await interaction.response.send_message(view=view)


async def setup(bot: commands.Bot):
    await bot.add_cog(Movies(bot))
