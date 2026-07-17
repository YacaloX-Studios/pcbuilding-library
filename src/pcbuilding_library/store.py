"""SQLite-backed build store with CRUD, favorites, and reviews."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Optional
from datetime import datetime

from pcbuilding_core.models.build import Build
from pcbuilding_core.models.component import Component
from pcbuilding_core.enums.categories import ComponentCategory
from pcbuilding_core.enums.currency import Currency


_DEFAULT_DB = Path.home() / ".pcbuilding" / "library.db"


class BuildStore:
    """SQLite-backed persistent storage for PC builds."""

    def __init__(self, db_path: str | Path | None = None):
        self._path = Path(db_path) if db_path else _DEFAULT_DB
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._path))
        self._conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS builds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                data TEXT NOT NULL,
                favorite INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                build_id INTEGER NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (build_id) REFERENCES builds(id) ON DELETE CASCADE
            );
        """)
        self._conn.commit()

    def save(self, build: Build) -> int:
        """Save a build, return its ID."""
        now = datetime.now().isoformat()
        data = json.dumps(self._serialize_build(build))
        cursor = self._conn.execute(
            "INSERT INTO builds (name, data, favorite, created_at, updated_at) VALUES (?, ?, 0, ?, ?)",
            (build.name, data, now, now),
        )
        self._conn.commit()
        return cursor.lastrowid

    def get(self, build_id: int) -> Optional[Build]:
        """Get a build by ID."""
        row = self._conn.execute("SELECT * FROM builds WHERE id = ?", (build_id,)).fetchone()
        if not row:
            return None
        return self._deserialize_build(json.loads(row["data"]), row["name"])

    def list_builds(self, favorite_only: bool = False) -> list[dict]:
        """List all builds (metadata only)."""
        if favorite_only:
            rows = self._conn.execute("SELECT * FROM builds WHERE favorite = 1 ORDER BY updated_at DESC").fetchall()
        else:
            rows = self._conn.execute("SELECT * FROM builds ORDER BY updated_at DESC").fetchall()
        return [
            {"id": row["id"], "name": row["name"], "favorite": bool(row["favorite"]),
             "created_at": row["created_at"], "updated_at": row["updated_at"]}
            for row in rows
        ]

    def update(self, build_id: int, build: Build) -> bool:
        """Update an existing build."""
        existing = self._conn.execute("SELECT id FROM builds WHERE id = ?", (build_id,)).fetchone()
        if not existing:
            return False
        now = datetime.now().isoformat()
        data = json.dumps(self._serialize_build(build))
        self._conn.execute(
            "UPDATE builds SET name = ?, data = ?, updated_at = ? WHERE id = ?",
            (build.name, data, now, build_id),
        )
        self._conn.commit()
        return True

    def delete(self, build_id: int) -> bool:
        """Delete a build and its reviews."""
        cursor = self._conn.execute("DELETE FROM builds WHERE id = ?", (build_id,))
        self._conn.commit()
        return cursor.rowcount > 0

    def set_favorite(self, build_id: int, favorite: bool) -> bool:
        """Toggle favorite status."""
        cursor = self._conn.execute(
            "UPDATE builds SET favorite = ? WHERE id = ?",
            (1 if favorite else 0, build_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def add_review(self, build_id: int, rating: int, comment: str = "") -> bool:
        """Add a review for a build."""
        if not 1 <= rating <= 5:
            return False
        build = self._conn.execute("SELECT id FROM builds WHERE id = ?", (build_id,)).fetchone()
        if not build:
            return False
        now = datetime.now().isoformat()
        self._conn.execute(
            "INSERT INTO reviews (build_id, rating, comment, created_at) VALUES (?, ?, ?, ?)",
            (build_id, rating, comment, now),
        )
        self._conn.commit()
        return True

    def get_reviews(self, build_id: int) -> list[dict]:
        """Get reviews for a build."""
        rows = self._conn.execute(
            "SELECT * FROM reviews WHERE build_id = ? ORDER BY created_at DESC", (build_id,)
        ).fetchall()
        return [
            {"id": row["id"], "rating": row["rating"], "comment": row["comment"],
             "created_at": row["created_at"]}
            for row in rows
        ]

    def search(self, query: str) -> list[dict]:
        """Search builds by name."""
        rows = self._conn.execute(
            "SELECT * FROM builds WHERE name LIKE ? ORDER BY updated_at DESC",
            (f"%{query}%",),
        ).fetchall()
        return [
            {"id": row["id"], "name": row["name"], "favorite": bool(row["favorite"])}
            for row in rows
        ]

    @property
    def count(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM builds").fetchone()[0]

    def close(self) -> None:
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def _serialize_build(self, build: Build) -> dict:
        return {
            "name": build.name,
            "components": [self._serialize_component(c) for c in build.components],
        }

    def _serialize_component(self, comp: Component) -> dict:
        return {
            "name": comp.name,
            "category": comp.category.value,
            "brand": comp.brand,
            "model": comp.model,
            "price": comp.price,
            "currency": comp.currency.value,
            "specs": dict(comp.specs),
        }

    def _deserialize_build(self, data: dict, name: str) -> Build:
        components = [self._deserialize_component(c) for c in data.get("components", [])]
        return Build(name=name, components=components)

    def _deserialize_component(self, data: dict) -> Component:
        return Component(
            name=data["name"],
            category=ComponentCategory.from_string(data.get("category", "Other")),
            brand=data.get("brand", ""),
            model=data.get("model", ""),
            price=data.get("price"),
            currency=Currency(data.get("currency", "COP")),
            specs=data.get("specs", {}),
        )
