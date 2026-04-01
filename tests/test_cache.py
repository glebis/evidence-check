import pytest
from pathlib import Path
from evidence_check.cache import ClaimCache

@pytest.fixture
def cache_db(tmp_path):
    return tmp_path / "test_cache.db"

@pytest.fixture
async def cache(cache_db):
    c = ClaimCache(cache_db)
    await c.init()
    yield c
    await c.close()

async def test_init_creates_tables(cache):
    assert cache._conn is not None

async def test_put_and_get(cache):
    verdict_dict = {"status": "confirmed", "confidence": 0.9}
    await cache.put("test_hash", "genomics", verdict_dict, ttl_days=90)
    result = await cache.get("test_hash")
    assert result is not None
    assert result["status"] == "confirmed"

async def test_get_missing_returns_none(cache):
    result = await cache.get("nonexistent")
    assert result is None

async def test_expired_returns_none(cache):
    verdict_dict = {"status": "confirmed"}
    await cache.put("expired_hash", "pubmed", verdict_dict, ttl_days=-1)
    result = await cache.get("expired_hash")
    assert result is None

async def test_clear_domain(cache):
    await cache.put("h1", "genomics", {"s": "a"}, ttl_days=90)
    await cache.put("h2", "pubmed", {"s": "b"}, ttl_days=90)
    await cache.clear(domain="genomics")
    assert await cache.get("h1") is None
    assert await cache.get("h2") is not None

async def test_clear_older_than(cache):
    await cache.put("old", "pubmed", {"s": "a"}, ttl_days=90)
    await cache.clear(older_than_days=0)
    assert await cache.get("old") is None

async def test_stats(cache):
    await cache.put("h1", "genomics", {"s": "a"}, ttl_days=90)
    await cache.put("h2", "pubmed", {"s": "b"}, ttl_days=90)
    stats = await cache.stats()
    assert stats["total"] == 2
    assert "genomics" in stats["by_domain"]

async def test_api_cache_put_get(cache):
    await cache.put_api("url_hash_1", {"data": "response"}, ttl_days=7)
    result = await cache.get_api("url_hash_1")
    assert result["data"] == "response"

async def test_api_cache_expired(cache):
    await cache.put_api("url_hash_2", {"data": "old"}, ttl_days=-1)
    result = await cache.get_api("url_hash_2")
    assert result is None
