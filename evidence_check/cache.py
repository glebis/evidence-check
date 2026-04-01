"""SQLite cache for claim verdicts and API responses."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import aiosqlite


class ClaimCache:
    """Async SQLite cache with TTL-based expiration."""

    def __init__(self, db_path: Path | str) -> None:
        self._db_path = str(db_path)
        self._conn: aiosqlite.Connection | None = None

    async def init(self) -> None:
        """Open connection and create tables."""
        self._conn = await aiosqlite.connect(self._db_path)
        await self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS claim_cache (
                claim_hash TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                verdict_json TEXT NOT NULL,
                checked_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS api_cache (
                url_hash TEXT PRIMARY KEY,
                response_json TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );
        """)
        await self._conn.commit()

    async def close(self) -> None:
        """Close the database connection."""
        if self._conn:
            await self._conn.close()
            self._conn = None

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    async def put(
        self,
        claim_hash: str,
        domain: str,
        verdict_dict: dict,
        ttl_days: int = 90,
    ) -> None:
        """Store a verdict in the cache."""
        now = self._now()
        expires = now + timedelta(days=ttl_days)
        await self._conn.execute(
            """INSERT OR REPLACE INTO claim_cache
               (claim_hash, domain, verdict_json, checked_at, expires_at)
               VALUES (?, ?, ?, ?, ?)""",
            (claim_hash, domain, json.dumps(verdict_dict), now.isoformat(), expires.isoformat()),
        )
        await self._conn.commit()

    async def get(self, claim_hash: str) -> dict | None:
        """Retrieve a cached verdict. Returns None if missing or expired."""
        cursor = await self._conn.execute(
            "SELECT verdict_json, expires_at FROM claim_cache WHERE claim_hash = ?",
            (claim_hash,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None

        expires = datetime.fromisoformat(row[1])
        if self._now() > expires:
            await self._conn.execute(
                "DELETE FROM claim_cache WHERE claim_hash = ?", (claim_hash,)
            )
            await self._conn.commit()
            return None

        return json.loads(row[0])

    async def put_api(
        self,
        url_hash: str,
        response_dict: dict,
        ttl_days: int = 7,
    ) -> None:
        """Store an API response in the cache."""
        now = self._now()
        expires = now + timedelta(days=ttl_days)
        await self._conn.execute(
            """INSERT OR REPLACE INTO api_cache
               (url_hash, response_json, fetched_at, expires_at)
               VALUES (?, ?, ?, ?)""",
            (url_hash, json.dumps(response_dict), now.isoformat(), expires.isoformat()),
        )
        await self._conn.commit()

    async def get_api(self, url_hash: str) -> dict | None:
        """Retrieve a cached API response. Returns None if missing or expired."""
        cursor = await self._conn.execute(
            "SELECT response_json, expires_at FROM api_cache WHERE url_hash = ?",
            (url_hash,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None

        expires = datetime.fromisoformat(row[1])
        if self._now() > expires:
            await self._conn.execute(
                "DELETE FROM api_cache WHERE url_hash = ?", (url_hash,)
            )
            await self._conn.commit()
            return None

        return json.loads(row[0])

    async def clear(
        self,
        domain: str | None = None,
        older_than_days: int | None = None,
    ) -> None:
        """Clear cache entries by domain or age."""
        if domain is not None:
            await self._conn.execute(
                "DELETE FROM claim_cache WHERE domain = ?", (domain,)
            )
        elif older_than_days is not None:
            cutoff = self._now() - timedelta(days=older_than_days)
            await self._conn.execute(
                "DELETE FROM claim_cache WHERE checked_at <= ?", (cutoff.isoformat(),)
            )
        else:
            await self._conn.execute("DELETE FROM claim_cache")
        await self._conn.commit()

    async def stats(self) -> dict:
        """Return cache statistics."""
        cursor = await self._conn.execute("SELECT COUNT(*) FROM claim_cache")
        total = (await cursor.fetchone())[0]

        cursor = await self._conn.execute(
            "SELECT domain, COUNT(*) FROM claim_cache GROUP BY domain"
        )
        by_domain = {row[0]: row[1] for row in await cursor.fetchall()}

        return {"total": total, "by_domain": by_domain}
