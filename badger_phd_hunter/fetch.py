from __future__ import annotations
import httpx

async def get_text(url: str, *, user_agent: str) -> str:
    headers = {"User-Agent": user_agent}
    async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
        r = await client.get(url, headers=headers)
        r.raise_for_status()
        return r.text

async def get_bytes(url: str, *, user_agent: str) -> bytes:
    headers = {"User-Agent": user_agent}
    async with httpx.AsyncClient(follow_redirects=True, timeout=60) as client:
        r = await client.get(url, headers=headers)
        r.raise_for_status()
        return r.content