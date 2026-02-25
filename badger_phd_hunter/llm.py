from __future__ import annotations
import httpx
import json

async def ollama_generate(ollama_url: str, model: str, prompt: str) -> str:
    async with httpx.AsyncClient(timeout=180) as client:
        r = await client.post(
            f"{ollama_url.rstrip('/')}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
        )
        r.raise_for_status()
        return (r.json().get("response") or "").strip()

async def derive_query_terms(ollama_url: str, model: str, interest: str) -> list[str]:
    prompt = (
        "Return 8-20 compact search terms as a JSON array. No extra text.\n\n"
        f"INTEREST:\n{interest}\n"
    )
    txt = await ollama_generate(ollama_url, model, prompt)
    try:
        arr = json.loads(txt)
        if isinstance(arr, list):
            return [str(x).strip() for x in arr if str(x).strip()][:30]
    except Exception:
        pass
    terms = []
    for part in txt.replace("\n", ",").split(","):
        p = part.strip(" -\t\r")
        if p:
            terms.append(p)
    return terms[:20]

async def enrich_listing(ollama_url: str, model: str, lang: str, listing_text: str) -> dict:
    prompt = (
        f"Summarise this PhD listing into {lang}.\n"
        "Do not invent facts. Preserve dates/numbers/URLs.\n"
        "Output strict JSON with keys: one_sentence_context, key_points (array), admission_criteria (string), stipend (string or empty).\n\n"
        f"LISTING_TEXT:\n{listing_text}\n"
    )
    raw = await ollama_generate(ollama_url, model, prompt)
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            obj.setdefault("one_sentence_context", "")
            obj.setdefault("key_points", [])
            obj.setdefault("admission_criteria", "")
            obj.setdefault("stipend", "")
            return obj
    except Exception:
        pass
    return {"one_sentence_context": "", "key_points": [], "admission_criteria": "", "stipend": ""}