# Movie Night Bot Discord Bot

## Overview

Movie Night Bot is a Python-based Discord bot designed to enhance movie night experiences. It allows users to suggest, vote, and browse movies, as well as interact with movie data from The Movie Database (TMDb).

## Features

- **Suggest Movies**: Suggest movies by category for movie night.
- **Vote for Movies**: Vote for suggested movies.
- **List Movies**: View all suggested movies and their votes.
- **Pick a Movie**: Randomly pick a movie from the top-voted ones.
- **Browse Movies**: Browse popular movies by category.
- **Trending Movies**: Show trending movies from TMDb.
- **Recommend Movies**: Suggest movies similar to a given title.
- **Top-Rated Movies**: Display top-rated movies in a genre.
- **Random Movie**: Get a random movie from a genre or year.

## Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/vicheanath/movie-night-bot.git
   cd who-watching
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   - Create a `.env` file in the root directory.
   - Add your Discord bot token and TMDb API key:
     ```properties
     DISCORD_TOKEN=your_discord_token
     TMDB_API_KEY=your_tmdb_api_key
     ```

## Usage

1. Run the bot:

   ```bash
   python bot.py
   ```

2. Invite the bot to your Discord server using the OAuth2 URL generated in the Discord Developer Portal.

## Commands

### Movie Commands

- `/suggest`: Suggest movies by category for movie night.
- `/vote`: Vote for a suggested movie.
- `/list`: List all suggested movies and their votes.
- `/pick`: Pick a movie randomly from top-voted ones.
- `/browse`: Browse 5 popular movies by category.
- `/random`: Get a random movie from a genre or year.
- `/trending`: Show trending movies from TMDb.
- `/recommend`: Suggest a movie similar to another one.
- `/toprated`: Show top-rated movies in a genre.

### Admin Commands

- `/reset`: Reset all suggested movies and votes.

## Dependencies

- `discord.py`
- `python-dotenv`
- `requests`
- `aiosqlite`
- `Flask`

## License

This project is licensed under the MIT License. See the LICENSE file for details.

## Contributing

Feel free to submit issues or pull requests to improve the bot.

## Acknowledgments

- [Discord.py](https://discordpy.readthedocs.io/)
- [TMDb API](https://www.themoviedb.org/documentation/api)
- [Flask](https://flask.palletsprojects.com/)



## Deployment

https://replit.com/