import discord
from discord.ext import commands
from discord import app_commands

ACCENT = 0x5865F2
GOLD = 0xFFD700
MOVIE_COLOR = 0xFF6B35
GREEN = 0x57F287
PURPLE = 0x9B59B6

CATEGORIES = {
    "overview": {
        "label": "Overview",
        "emoji": "🏠",
        "accent": ACCENT,
        "description": "About Movie Night Bot",
    },
    "movies": {
        "label": "Movies",
        "emoji": "🎬",
        "accent": MOVIE_COLOR,
        "description": "Suggest, vote & manage",
    },
    "discovery": {
        "label": "Discovery",
        "emoji": "🔍",
        "accent": ACCENT,
        "description": "Browse & explore films",
    },
    "analytics": {
        "label": "Analytics",
        "emoji": "📊",
        "accent": GREEN,
        "description": "Stats & participation",
    },
}

HELP_CONTENT = {
    "overview": (
        "# 🎬 Movie Night Bot\n"
        "### Your ultimate Discord companion for movie nights\n\n"
        "Movie Night Bot helps your server pick what to watch together — from suggesting and voting on films to tracking who participates and what genres your group loves.\n\n"
        "**Getting Started:**\n"
        "1. `/suggest` — Add movies to tonight's pool\n"
        "2. `/vote` — Cast your vote for a movie\n"
        "3. `/pick` — Draw the winner!\n\n"
        "**Explore Categories Below ↓**\n"
        "-# 🎬 Movies · 🔍 Discovery · 📊 Analytics"
    ),
    "movies": (
        "# 🎬 Movie Commands\n"
        "Manage your movie night from suggestion to winner.\n\n"
        "### `/suggest [genre]`\n"
        "Suggest 3 popular movies from a chosen genre. They're added to the voting pool immediately.\n\n"
        "### `/vote [title]`\n"
        "Cast your vote for a suggested movie. One vote per person per movie — tracked per user.\n\n"
        "### `/list`\n"
        "See all suggested movies ranked by vote count with visual vote bars.\n\n"
        "### `/pick`\n"
        "Draw the winner from the top-voted movies. Displays full details and logs the session to analytics.\n\n"
        "### `/reset` *(Admin)*\n"
        "Clear all suggestions and votes to start a fresh movie night."
    ),
    "discovery": (
        "# 🔍 Discovery Commands\n"
        "Explore and find new films to watch.\n\n"
        "### `/browse [genre] [count?]`\n"
        "Browse the most popular movies in any genre. Shows 1–8 films.\n\n"
        "### `/trending [today/week]`\n"
        "See what the world is watching — today's or this week's trending movies on TMDb.\n\n"
        "### `/recommend [title]`\n"
        "Get 5 movies similar to one you already love.\n\n"
        "### `/toprated [genre]`\n"
        "Discover the highest-rated, critically acclaimed films in any genre.\n\n"
        "### `/random [genre?] [year?]`\n"
        "Get a random movie discovery — optionally filtered by genre or release year.\n\n"
        "### `/nowplaying`\n"
        "See what's currently in theaters.\n\n"
        "### `/upcoming`\n"
        "See movies coming soon to theaters.\n\n"
        "### `/search [query]`\n"
        "Search TMDb for any movie by title."
    ),
    "analytics": (
        "# 📊 Analytics Commands\n"
        "Track your server's movie night history and engagement.\n\n"
        "### `/analytics`\n"
        "Full dashboard — participation trends, genre distribution, and overall server stats. Includes graphs.\n\n"
        "### `/leaderboard`\n"
        "Ranked leaderboard of the most active voters with a visual chart.\n\n"
        "### `/history`\n"
        "Review all past movie nights — winners, vote counts, participants, and dates.\n\n"
        "### `/mystats`\n"
        "Your personal stats — votes cast, movies suggested, ranking, and recent activity. Private to you."
    ),
}


class HelpCategorySelect(discord.ui.Select):
    def __init__(self, current: str = "overview"):
        options = [
            discord.SelectOption(
                emoji=meta["emoji"],
                label=meta["label"],
                value=key,
                description=meta["description"],
                default=(key == current),
            )
            for key, meta in CATEGORIES.items()
        ]
        super().__init__(
            placeholder="📂 Browse help categories…",
            options=options,
            custom_id="help_select",
        )

    async def callback(self, interaction: discord.Interaction):
        selected = self.values[0]
        new_view = HelpView(selected)
        await interaction.response.edit_message(view=new_view)


class HelpView(discord.ui.LayoutView):
    def __init__(self, category: str = "overview"):
        super().__init__(timeout=300)
        self.category = category

        meta = CATEGORIES[category]
        content = HELP_CONTENT[category]

        content_container = discord.ui.Container(accent_colour=meta["accent"])
        content_container.add_item(discord.ui.TextDisplay(content=content))
        self.add_item(content_container)

        nav_container = discord.ui.Container(accent_colour=ACCENT)
        nav_container.add_item(discord.ui.TextDisplay(content="-# Select a category to explore commands"))
        nav_container.add_item(discord.ui.ActionRow(HelpCategorySelect(category)))
        self.add_item(nav_container)

    async def on_timeout(self):
        pass


class Help(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="help", description="Explore all Movie Night Bot commands")
    @app_commands.describe(category="Jump straight to a category")
    @app_commands.choices(category=[
        app_commands.Choice(name=f"{meta['emoji']} {meta['label']}", value=key)
        for key, meta in CATEGORIES.items()
    ])
    async def help(self, interaction: discord.Interaction, category: app_commands.Choice[str] = None):
        cat = category.value if category else "overview"
        view = HelpView(cat)
        await interaction.response.send_message(view=view, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Help(bot))
