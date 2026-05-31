import io
import datetime
import discord
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

DARK_BG = "#1e1f22"
CARD_BG = "#2b2d31"
ACCENT = "#5865f2"
GOLD = "#ffd700"
GREEN = "#57f287"
RED = "#ed4245"
TEXT = "#ffffff"
SUBTEXT = "#b5bac1"

GRADIENT_COLORS = ["#5865f2", "#4752c4", "#3a42a8", "#2d338c", "#1e2470"]
HEAT_COLORS = ["#5865f2", "#7289da", "#99aab5", "#ffd700", "#ff6b35"]


def _apply_style(fig, ax):
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(CARD_BG)
    ax.tick_params(colors=SUBTEXT, labelsize=9)
    ax.xaxis.label.set_color(SUBTEXT)
    ax.yaxis.label.set_color(SUBTEXT)
    ax.title.set_color(TEXT)
    for spine in ax.spines.values():
        spine.set_edgecolor("#3f4248")
    ax.grid(axis="y", color="#3f4248", linestyle="--", alpha=0.5, linewidth=0.7)
    ax.set_axisbelow(True)


def _fig_to_file(fig, filename: str) -> discord.File:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    plt.close(fig)
    return discord.File(fp=buf, filename=filename)


def make_participation_chart(sessions: list[tuple]) -> discord.File:
    if not sessions:
        return _empty_chart("No movie night data yet.", "participation.png")

    labels = []
    counts = []
    for title, count, held_at in sessions:
        try:
            date = datetime.datetime.fromisoformat(held_at).strftime("%b %d")
        except Exception:
            date = "?"
        short = title[:18] + "…" if len(title) > 18 else title
        labels.append(f"{short}\n{date}")
        counts.append(count)

    fig, ax = plt.subplots(figsize=(10, 4.5))
    _apply_style(fig, ax)

    x = np.arange(len(labels))
    bars = ax.bar(x, counts, color=ACCENT, width=0.6, zorder=3, linewidth=0)
    for bar, val in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.1,
            str(val),
            ha="center", va="bottom", color=TEXT, fontsize=9, fontweight="bold",
        )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8, color=SUBTEXT)
    ax.set_ylabel("Participants", color=SUBTEXT)
    ax.set_title("🎬  Movie Night Participation", color=TEXT, fontsize=13, fontweight="bold", pad=12)
    ax.set_ylim(0, max(counts) * 1.25 if counts else 5)
    fig.tight_layout()
    return _fig_to_file(fig, "participation.png")


def make_leaderboard_chart(voters: list[tuple]) -> discord.File:
    if not voters:
        return _empty_chart("No votes recorded yet.", "leaderboard.png")

    names = [row[0][:20] for row in voters]
    counts = [row[1] for row in voters]

    fig, ax = plt.subplots(figsize=(9, max(3.5, len(names) * 0.55)))
    _apply_style(fig, ax)
    ax.grid(axis="x", color="#3f4248", linestyle="--", alpha=0.5, linewidth=0.7)
    ax.grid(axis="y", visible=False)

    colors = [GOLD if i == 0 else ACCENT for i in range(len(names))]
    bars = ax.barh(range(len(names)), counts, color=colors, height=0.6, zorder=3, linewidth=0)

    for bar, val in zip(bars, counts):
        ax.text(
            bar.get_width() + 0.15,
            bar.get_y() + bar.get_height() / 2,
            str(val),
            va="center", color=TEXT, fontsize=9, fontweight="bold",
        )

    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, color=SUBTEXT, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Total Votes Cast", color=SUBTEXT)
    ax.set_title("🏆  Top Voters Leaderboard", color=TEXT, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlim(0, max(counts) * 1.3 if counts else 5)
    fig.tight_layout()
    return _fig_to_file(fig, "leaderboard.png")


def make_genre_chart(genres: list[tuple]) -> discord.File:
    if not genres:
        return _empty_chart("No genre data yet.", "genres.png")

    labels = [row[0] or "Unknown" for row in genres]
    sizes = [row[1] for row in genres]

    palette = [
        "#5865f2", "#ffd700", "#57f287", "#ff6b35", "#ed4245",
        "#eb459e", "#fee75c", "#3ba55d", "#4752c4", "#99aab5",
    ]
    colors = [palette[i % len(palette)] for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(7, 5))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(DARK_BG)

    wedges, texts, autotexts = ax.pie(
        sizes,
        labels=None,
        colors=colors,
        autopct="%1.1f%%",
        startangle=140,
        pctdistance=0.78,
        wedgeprops={"linewidth": 2, "edgecolor": DARK_BG},
    )
    for at in autotexts:
        at.set_color(TEXT)
        at.set_fontsize(8)

    ax.legend(
        wedges, labels,
        loc="center left",
        bbox_to_anchor=(1, 0, 0.5, 1),
        frameon=False,
        labelcolor=SUBTEXT,
        fontsize=9,
    )
    ax.set_title("🎭  Genre Distribution", color=TEXT, fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    return _fig_to_file(fig, "genres.png")


def make_activity_chart(sessions: list[tuple]) -> discord.File:
    if not sessions:
        return _empty_chart("No session history yet.", "activity.png")

    dates = []
    votes = []
    for title, total_votes, participant_count, genre, held_at in sessions:
        try:
            dates.append(datetime.datetime.fromisoformat(held_at))
        except Exception:
            dates.append(datetime.datetime.utcnow())
        votes.append(total_votes)

    fig, ax = plt.subplots(figsize=(10, 4))
    _apply_style(fig, ax)

    ax.plot(dates, votes, color=ACCENT, linewidth=2.5, marker="o", markersize=7, markerfacecolor=GOLD, markeredgecolor=DARK_BG, markeredgewidth=1.5, zorder=4)
    ax.fill_between(dates, votes, alpha=0.15, color=ACCENT)

    ax.set_ylabel("Total Votes", color=SUBTEXT)
    ax.set_title("📈  Voting Activity Over Time", color=TEXT, fontsize=13, fontweight="bold", pad=12)
    ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    return _fig_to_file(fig, "activity.png")


def _empty_chart(message: str, filename: str) -> discord.File:
    fig, ax = plt.subplots(figsize=(6, 3))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(CARD_BG)
    ax.text(0.5, 0.5, message, ha="center", va="center", color=SUBTEXT, fontsize=12, transform=ax.transAxes)
    ax.set_axis_off()
    return _fig_to_file(fig, filename)
