"""
Async database connection pool using asyncpg.
"""

import os
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is not set")

# Global connection pool
_pool: asyncpg.Pool | None = None


async def init_db() -> asyncpg.Pool:
    """Initialise the asyncpg connection pool."""
    global _pool
    _pool = await asyncpg.create_pool(
        DATABASE_URL,
        min_size=2,
        max_size=10,
    )
    return _pool


async def close_db() -> None:
    """Close the connection pool."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


def get_pool() -> asyncpg.Pool:
    """Return the active connection pool (call after init_db)."""
    if _pool is None:
        raise RuntimeError("Database pool not initialised – call init_db() first")
    return _pool
