import discord
from discord.ext import commands
from discord import app_commands

from utils import tmdb

ACCENT = 0x5865F2
MOVIE_COLOR = 0xFF6B35
ERROR = 0xED4245
GOLD = 0xFFD700
SUCCESS = 0x57F287


def _build_movie_list_view(title_text: str, movies: list[dict], accent: int = ACCENT) -> discord.ui.LayoutView:
    view = discord.ui.LayoutView()

    header = discord.ui.Container(accent_colour=accent)
    header.add_item(discord.ui.TextDisplay(content=title_text))
    view.add_item(header)

    for i, movie in enumerate(movies, 1):
        name = movie.get("title", "Unknown")
        rating = movie.get("vote_average", 0)
        release = movie.get("release_date", "Unknown")
        overview = movie.get("overview", "No overview available.")
        if len(overview) > 130:
            overview = overview[:127] + "…"
        stars = tmdb.star_rating(rating)

        container = discord.ui.Container(accent_colour=ACCENT)
        container.add_item(discord.ui.TextDisplay(
            content=f"### {i}. {name}\n-# {stars} **{rating:.1f}/10** · 📅 {release}\n{overview}"
        ))

        if movie.get("poster_path"):
            container.add_item(discord.ui.MediaGallery(
                discord.MediaGalleryItem(
                    media=discord.UnfurledMediaItem(url=tmdb.poster_url(movie["poster_path"]))
                )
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

    return view


class Discovery(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="browse", description="Browse top movies by genre")
    @app_commands.describe(genre="Genre to browse", count="How many movies to show (1–8)")
    @app_commands.choices(genre=[
        app_commands.Choice(name=v, value=k) for k, v in tmdb.GENRES.items()
    ])
    async def browse(
        self,
        interaction: discord.Interaction,
        genre: app_commands.Choice[int],
        count: app_commands.Range[int, 1, 8] = 5,
    ):
        await interaction.response.defer()
        movies = await tmdb.fetch_movies_by_genre(genre.value, limit=count)

        if not movies:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## ❌ No Results\nCouldn't find movies for **{genre.name}**."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = _build_movie_list_view(
            f"## 🎬 Top {genre.name} Movies\n-# Showing {len(movies)} popular picks",
            movies, accent=MOVIE_COLOR,
        )
        await interaction.followup.send(view=view)

    @app_commands.command(name="trending", description="See what's trending on TMDb today or this week")
    @app_commands.describe(window="Today's trending or this week's")
    @app_commands.choices(window=[
        app_commands.Choice(name="Today", value="day"),
        app_commands.Choice(name="This Week", value="week"),
    ])
    async def trending(self, interaction: discord.Interaction, window: app_commands.Choice[str] = None):
        await interaction.response.defer()
        time_window = window.value if window else "day"
        label = "Today" if time_window == "day" else "This Week"
        movies = await tmdb.fetch_trending(time_window=time_window, limit=7)

        if not movies:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="## ❌ No Trending Data\nCouldn't fetch trending movies right now."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = _build_movie_list_view(
            f"## 📈 Trending {label}\n-# What the world is watching right now",
            movies, accent=0xEB459E,
        )
        await interaction.followup.send(view=view)

    @app_commands.command(name="recommend", description="Get movies similar to one you love")
    @app_commands.describe(title="The movie you want recommendations based on")
    async def recommend(self, interaction: discord.Interaction, title: str):
        await interaction.response.defer()

        results = await tmdb.search_movies(title, limit=1)
        if not results:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## ❌ Not Found\nCouldn't find **{title}** on TMDb. Check the spelling and try again."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        source = results[0]
        similar = await tmdb.fetch_similar(source["id"], limit=5)

        if not similar:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## 😔 No Recommendations\nNo similar movies found for **{source['title']}**."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = _build_movie_list_view(
            f"## 🎯 Because You Like *{source['title']}*\n-# {len(similar)} similar films you might enjoy",
            similar, accent=SUCCESS,
        )
        await interaction.followup.send(view=view)

    @app_commands.command(name="toprated", description="Discover the highest-rated movies in a genre")
    @app_commands.describe(genre="Genre to explore")
    @app_commands.choices(genre=[
        app_commands.Choice(name=v, value=k) for k, v in tmdb.GENRES.items()
    ])
    async def toprated(self, interaction: discord.Interaction, genre: app_commands.Choice[int]):
        await interaction.response.defer()
        movies = await tmdb.fetch_top_rated(genre.value, limit=5)

        if not movies:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## ❌ No Results\nCouldn't find top-rated **{genre.name}** movies."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = _build_movie_list_view(
            f"## ⭐ Top-Rated {genre.name} Films\n-# Critically acclaimed picks",
            movies, accent=GOLD,
        )
        await interaction.followup.send(view=view)

    @app_commands.command(name="random", description="Discover a random movie, optionally filtered by genre or year")
    @app_commands.describe(genre="Filter by genre (optional)", year="Filter by release year (optional)")
    @app_commands.choices(genre=[
        app_commands.Choice(name=v, value=k) for k, v in tmdb.GENRES.items()
    ])
    async def random_movie(
        self,
        interaction: discord.Interaction,
        genre: app_commands.Choice[int] = None,
        year: app_commands.Range[int, 1900, 2030] = None,
    ):
        await interaction.response.defer()
        movie = await tmdb.fetch_random(
            genre_id=genre.value if genre else None,
            year=year,
        )

        if not movie:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="## ❌ No Results\nCouldn't find a random movie. Try different filters."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        name = movie.get("title", "Unknown")
        rating = movie.get("vote_average", 0)
        release = movie.get("release_date", "Unknown")
        overview = movie.get("overview", "No overview available.")
        if len(overview) > 200:
            overview = overview[:197] + "…"
        stars = tmdb.star_rating(rating)

        filters = []
        if genre:
            filters.append(f"Genre: {genre.name}")
        if year:
            filters.append(f"Year: {year}")
        filter_line = " · ".join(filters) if filters else "No filters"

        view = discord.ui.LayoutView()
        container = discord.ui.Container(accent_colour=ACCENT)
        container.add_item(discord.ui.TextDisplay(
            content=f"## 🎲 Random Discovery\n### {name}\n-# {stars} **{rating:.1f}/10** · 📅 {release} · {filter_line}\n\n{overview}"
        ))

        if movie.get("poster_path"):
            container.add_item(discord.ui.MediaGallery(
                discord.MediaGalleryItem(
                    media=discord.UnfurledMediaItem(url=tmdb.poster_url(movie["poster_path"]))
                )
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
        await interaction.followup.send(view=view)

    @app_commands.command(name="nowplaying", description="See what's currently in theaters")
    async def now_playing(self, interaction: discord.Interaction):
        await interaction.response.defer()
        movies = await tmdb.fetch_now_playing(limit=5)

        if not movies:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="## ❌ No Data\nCouldn't fetch now playing movies."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = _build_movie_list_view(
            "## 🍿 Now Playing in Theaters\n-# Currently showing on the big screen",
            movies, accent=MOVIE_COLOR,
        )
        await interaction.followup.send(view=view)

    @app_commands.command(name="upcoming", description="See movies coming soon to theaters")
    async def upcoming(self, interaction: discord.Interaction):
        await interaction.response.defer()
        movies = await tmdb.fetch_upcoming(limit=5)

        if not movies:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content="## ❌ No Data\nCouldn't fetch upcoming movies."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = _build_movie_list_view(
            "## 🎟️ Coming Soon\n-# Upcoming theatrical releases",
            movies, accent=0xEB459E,
        )
        await interaction.followup.send(view=view)

    @app_commands.command(name="search", description="Search for any movie on TMDb")
    @app_commands.describe(query="Movie title to search for")
    async def search(self, interaction: discord.Interaction, query: str):
        await interaction.response.defer()
        movies = await tmdb.search_movies(query, limit=5)

        if not movies:
            view = discord.ui.LayoutView()
            view.add_item(discord.ui.Container(
                discord.ui.TextDisplay(content=f"## ❌ No Results\nNo movies found for **\"{query}\"**."),
                accent_colour=ERROR,
            ))
            await interaction.followup.send(view=view, ephemeral=True)
            return

        view = _build_movie_list_view(
            f"## 🔍 Search Results\n-# Results for: *{query}*",
            movies,
        )
        await interaction.followup.send(view=view)


async def setup(bot: commands.Bot):
    await bot.add_cog(Discovery(bot))
