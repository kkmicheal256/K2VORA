"""Persistent song and lyrics library used by the live presentation workspace."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


class LyricsLibrary:
    """Small local SQLite catalogue for reusable songs and presentation lyrics."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS songs (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    lyrics TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.commit()

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def save(self, title: str, lyrics: str) -> int:
        title, lyrics = title.strip(), lyrics.strip()
        if not title:
            raise ValueError("Enter a song or presentation title.")
        if not lyrics:
            raise ValueError("Enter lyrics or presentation text.")
        now = datetime.now(timezone.utc).isoformat()
        with closing(self.connect()) as db:
            with db:
                db.execute("""
                    INSERT INTO songs(title, lyrics, updated_at) VALUES (?, ?, ?)
                    ON CONFLICT(title) DO UPDATE SET lyrics=excluded.lyrics,
                        updated_at=excluded.updated_at
                """, (title, lyrics, now))
                row = db.execute("SELECT id FROM songs WHERE title=?", (title,)).fetchone()
                return int(row["id"])

    def list_songs(self) -> list[tuple[int, str]]:
        with closing(self.connect()) as db:
            rows = db.execute("SELECT id,title FROM songs ORDER BY title COLLATE NOCASE").fetchall()
        return [(int(row["id"]), str(row["title"])) for row in rows]

    def get(self, song_id: int) -> tuple[str, str] | None:
        with closing(self.connect()) as db:
            row = db.execute("SELECT title,lyrics FROM songs WHERE id=?", (int(song_id),)).fetchone()
        return (str(row["title"]), str(row["lyrics"])) if row else None

    def delete(self, song_id: int) -> bool:
        with closing(self.connect()) as db:
            with db:
                cursor = db.execute("DELETE FROM songs WHERE id=?", (int(song_id),))
                return cursor.rowcount > 0
