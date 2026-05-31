import aiohttp
import os

TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_BASE = "https://api.themoviedb.org/3"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"
TMDB_MOVIE_BASE = "https://www.themoviedb.org/movie"

GENRES: dict[int, str] = {
    28: "Action",
    12: "Adventure",
    16: "Animation",
    35: "Comedy",
    80: "Crime",
    99: "Documentary",
    18: "Drama",
    10751: "Family",
    14: "Fantasy",
    27: "Horror",
    9648: "Mystery",
    10749: "Romance",
    878: "Sci-Fi",
    53: "Thriller",
    37: "Western",
}

GENRE_CHOICES = [
    {"name": name, "value": gid} for gid, name in GENRES.items()
]


def poster_url(path: str | None) -> str | None:
    if not path:
        return None
    return f"{POSTER_BASE}{path}"


def movie_page_url(movie_id: int | str) -> str:
    return f"{TMDB_MOVIE_BASE}/{movie_id}"


async def _get(session: aiohttp.ClientSession, path: str, **params) -> dict:
    params["api_key"] = TMDB_API_KEY
    async with session.get(f"{TMDB_BASE}{path}", params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
        resp.raise_for_status()
        return await resp.json()


async def fetch_movies_by_genre(genre_id: int, limit: int = 5, page: int = 1) -> list[dict]:
    async with aiohttp.ClientSession() as session:
        data = await _get(session, "/discover/movie", with_genres=genre_id, sort_by="popularity.desc", page=page)
        return data.get("results", [])[:limit]


async def fetch_trending(time_window: str = "day", limit: int = 8) -> list[dict]:
    async with aiohttp.ClientSession() as session:
        data = await _get(session, f"/trending/movie/{time_window}")
        return data.get("results", [])[:limit]


async def search_movies(query: str, limit: int = 5) -> list[dict]:
    async with aiohttp.ClientSession() as session:
        data = await _get(session, "/search/movie", query=query)
        return data.get("results", [])[:limit]


async def fetch_movie_details(movie_id: int | str) -> dict | None:
    async with aiohttp.ClientSession() as session:
        try:
            return await _get(session, f"/movie/{movie_id}", append_to_response="credits,keywords")
        except Exception:
            return None


async def fetch_similar(movie_id: int | str, limit: int = 5) -> list[dict]:
    async with aiohttp.ClientSession() as session:
        data = await _get(session, f"/movie/{movie_id}/similar")
        return data.get("results", [])[:limit]


async def fetch_top_rated(genre_id: int, limit: int = 5) -> list[dict]:
    async with aiohttp.ClientSession() as session:
        data = await _get(
            session, "/discover/movie",
            with_genres=genre_id,
            sort_by="vote_average.desc",
            vote_count_gte=500,
        )
        return data.get("results", [])[:limit]


async def fetch_random(genre_id: int | None = None, year: int | None = None) -> dict | None:
    import random
    params: dict = {"sort_by": "popularity.desc", "page": random.randint(1, 5)}
    if genre_id:
        params["with_genres"] = genre_id
    if year:
        params["primary_release_year"] = year
    async with aiohttp.ClientSession() as session:
        data = await _get(session, "/discover/movie", **params)
        results = data.get("results", [])
        return random.choice(results) if results else None


async def fetch_now_playing(limit: int = 5) -> list[dict]:
    async with aiohttp.ClientSession() as session:
        data = await _get(session, "/movie/now_playing")
        return data.get("results", [])[:limit]


async def fetch_upcoming(limit: int = 5) -> list[dict]:
    async with aiohttp.ClientSession() as session:
        data = await _get(session, "/movie/upcoming")
        return data.get("results", [])[:limit]


def format_runtime(minutes: int | None) -> str:
    if not minutes:
        return "Unknown"
    h, m = divmod(minutes, 60)
    return f"{h}h {m}m" if h else f"{m}m"


def star_rating(score: float) -> str:
    filled = round(score / 2)
    return "★" * filled + "☆" * (5 - filled)
