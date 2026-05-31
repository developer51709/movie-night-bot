import discord
from discord.ext import commands
from dotenv import load_dotenv
import os
import asyncio

from utils.db import init_db

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

COGS = [
    "cogs.movies",
    "cogs.discovery",
    "cogs.analytics",
    "cogs.help",
]

ACCENT = 0x5865F2
GREEN = 0x57F287


class MovieNightBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)

    async def setup_hook(self):
        await init_db()
        for cog in COGS:
            try:
                await self.load_extension(cog)
                print(f"  ✓ Loaded {cog}")
            except Exception as e:
                print(f"  ✗ Failed to load {cog}: {e}")
        synced = await self.tree.sync()
        print(f"  ✓ Synced {len(synced)} slash commands")

    async def on_ready(self):
        print(f"\n{'─' * 40}")
        print(f"  🎬 Movie Night Bot  |  {self.user}")
        print(f"  Servers: {len(self.guilds)}")
        print(f"{'─' * 40}\n")
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="movie night 🎬 | /help",
            )
        )

    async def on_app_command_error(self, interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
        message = "An unexpected error occurred. Please try again."

        if isinstance(error, discord.app_commands.CommandOnCooldown):
            message = f"Slow down! Try again in **{error.retry_after:.1f}s**."
        elif isinstance(error, discord.app_commands.MissingPermissions):
            message = "You don't have permission to use this command."
        elif isinstance(error, discord.app_commands.BotMissingPermissions):
            message = "I'm missing permissions to do that."

        view = discord.ui.LayoutView()
        view.add_item(discord.ui.Container(
            discord.ui.TextDisplay(content=f"## ❌ Error\n{message}"),
            accent_colour=0xED4245,
        ))

        try:
            if interaction.response.is_done():
                await interaction.followup.send(view=view, ephemeral=True)
            else:
                await interaction.response.send_message(view=view, ephemeral=True)
        except Exception:
            pass

        print(f"[ERROR] /{interaction.command.name if interaction.command else '?'}: {error}")


def main():
    if not TOKEN:
        print("❌ DISCORD_TOKEN not set. Check your .env file.")
        return

    bot = MovieNightBot()
    asyncio.run(bot.start(TOKEN))


if __name__ == "__main__":
    main()
