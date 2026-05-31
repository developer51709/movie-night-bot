import aiosqlite
import datetime

DB_FILE = "movies.db"


async def init_db():
    async with aiosqlite.connect(DB_FILE) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS movies (
                movie_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                votes INTEGER NOT NULL DEFAULT 0,
                poster TEXT,
                genre TEXT,
                suggested_date TEXT,
                suggested_by TEXT
            );

            CREATE TABLE IF NOT EXISTS user_votes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                user_name TEXT NOT NULL,
                movie_id TEXT NOT NULL,
                movie_title TEXT NOT NULL,
                voted_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id TEXT NOT NULL,
                movie_title TEXT NOT NULL,
                total_votes INTEGER NOT NULL DEFAULT 0,
                participant_count INTEGER NOT NULL DEFAULT 0,
                genre TEXT,
                held_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                user_name TEXT NOT NULL,
                movie_id TEXT NOT NULL,
                movie_title TEXT NOT NULL,
                genre TEXT,
                suggested_at TEXT NOT NULL
            );
        """)

        for col in [
            ("movies", "genre", "TEXT"),
            ("movies", "suggested_by", "TEXT"),
        ]:
            try:
                await db.execute(f"ALTER TABLE {col[0]} ADD COLUMN {col[1]} {col[2]}")
            except aiosqlite.OperationalError:
                pass

        await db.commit()


async def add_movie(movie_id: str, title: str, poster: str | None, genre: str | None = None, suggested_by: str | None = None):
    today = datetime.date.today().isoformat()
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            "INSERT OR IGNORE INTO movies (movie_id, title, votes, poster, genre, suggested_date, suggested_by) VALUES (?, ?, 0, ?, ?, ?, ?)",
            (movie_id, title, poster, genre, today, suggested_by),
        )
        await db.commit()


async def movie_exists(movie_id: str) -> bool:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT 1 FROM movies WHERE movie_id = ?", (movie_id,)) as cur:
            return await cur.fetchone() is not None


async def vote_movie(title: str, user_id: str, user_name: str) -> tuple[str | None, int | None, bool]:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT movie_id, title, votes FROM movies WHERE LOWER(title) = LOWER(?)", (title,)) as cur:
            row = await cur.fetchone()
        if not row:
            return None, None, False

        movie_id, real_title, votes = row

        async with db.execute(
            "SELECT 1 FROM user_votes WHERE user_id = ? AND movie_id = ?", (user_id, movie_id)
        ) as cur:
            already_voted = await cur.fetchone() is not None

        if already_voted:
            return real_title, votes, True

        votes += 1
        await db.execute("UPDATE movies SET votes = ? WHERE movie_id = ?", (votes, movie_id))
        await db.execute(
            "INSERT INTO user_votes (user_id, user_name, movie_id, movie_title, voted_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, user_name, movie_id, real_title, datetime.datetime.utcnow().isoformat()),
        )
        await db.commit()
        return real_title, votes, False


async def list_movies() -> list[tuple]:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT title, votes, poster FROM movies ORDER BY votes DESC") as cur:
            return await cur.fetchall()


async def pick_movie() -> tuple | None:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT movie_id, title, votes, poster, genre FROM movies ORDER BY votes DESC") as cur:
            rows = await cur.fetchall()
        if not rows:
            return None
        import random
        top_votes = rows[0][2]
        top = [r for r in rows if r[2] == top_votes]
        return random.choice(top)


async def record_session(movie_id: str, movie_title: str, total_votes: int, genre: str | None):
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            "SELECT COUNT(DISTINCT user_id) FROM user_votes WHERE movie_id = ?", (movie_id,)
        ) as cur:
            row = await cur.fetchone()
        participant_count = row[0] if row else 0

        await db.execute(
            "INSERT INTO sessions (movie_id, movie_title, total_votes, participant_count, genre, held_at) VALUES (?, ?, ?, ?, ?, ?)",
            (movie_id, movie_title, total_votes, participant_count, genre, datetime.datetime.utcnow().isoformat()),
        )
        await db.commit()


async def reset_movies():
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute("DELETE FROM movies")
        await db.execute("DELETE FROM user_votes")
        await db.commit()


async def fetch_movies_suggested_today() -> list[str]:
    today = datetime.date.today().isoformat()
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT movie_id FROM movies WHERE suggested_date = ?", (today,)) as cur:
            return [row[0] for row in await cur.fetchall()]


async def log_suggestion(user_id: str, user_name: str, movie_id: str, movie_title: str, genre: str | None):
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            "INSERT INTO suggestions (user_id, user_name, movie_id, movie_title, genre, suggested_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, user_name, movie_id, movie_title, genre, datetime.datetime.utcnow().isoformat()),
        )
        await db.commit()


async def get_leaderboard(limit: int = 10) -> list[tuple]:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            "SELECT user_name, COUNT(*) as total_votes FROM user_votes GROUP BY user_id ORDER BY total_votes DESC LIMIT ?",
            (limit,),
        ) as cur:
            return await cur.fetchall()


async def get_session_history(limit: int = 10) -> list[tuple]:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            "SELECT movie_title, total_votes, participant_count, genre, held_at FROM sessions ORDER BY held_at DESC LIMIT ?",
            (limit,),
        ) as cur:
            return await cur.fetchall()


async def get_genre_stats() -> list[tuple]:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            "SELECT genre, COUNT(*) as count FROM suggestions WHERE genre IS NOT NULL GROUP BY genre ORDER BY count DESC",
        ) as cur:
            return await cur.fetchall()


async def get_participation_trend(limit: int = 10) -> list[tuple]:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            "SELECT movie_title, participant_count, held_at FROM sessions ORDER BY held_at DESC LIMIT ?",
            (limit,),
        ) as cur:
            rows = await cur.fetchall()
        return list(reversed(rows))


async def get_total_stats() -> dict:
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT COUNT(*) FROM sessions") as cur:
            sessions = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(DISTINCT user_id) FROM user_votes") as cur:
            unique_voters = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM user_votes") as cur:
            total_votes = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM suggestions") as cur:
            total_suggestions = (await cur.fetchone())[0]
        async with db.execute("SELECT movie_title FROM sessions ORDER BY total_votes DESC LIMIT 1") as cur:
            row = await cur.fetchone()
            most_popular = row[0] if row else "None yet"
    return {
        "sessions": sessions,
        "unique_voters": unique_voters,
        "total_votes": total_votes,
        "total_suggestions": total_suggestions,
        "most_popular": most_popular,
    }
