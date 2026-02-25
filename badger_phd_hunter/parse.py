from __future__ import annotations
import re
from bs4 import BeautifulSoup
from typing import List, Tuple

_ws = re.compile(r"\s+")

def _clean(s: str) -> str:
    return _ws.sub(" ", (s or "").strip())

def _extract_stipend(text: str) -> str:
    # crude but practical: look for currency patterns and "stipend"
    patterns = [
        r"(stipend[^\n\.]{0,80})",
        r"(£\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?[^\n\.]{0,40})",
        r"(\$\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?[^\n\.]{0,40})",
        r"(€\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?[^\n\.]{0,40})",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return _clean(m.group(1))
    return ""

def extract_listing_fields(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")

    def text_of(selector: str) -> str:
        el = soup.select_one(selector)
        return _clean(el.get_text(" ", strip=True)) if el else ""

    title = text_of("h1")

    university = ""
    department = ""
    h3 = soup.find("h3")
    if h3:
        h3_text = _clean(h3.get_text(" ", strip=True))
        parts = [p.strip() for p in re.split(r"\s{2,}|\u00a0\u00a0+", h3_text) if p.strip()]
        if parts:
            university = parts[0]
        if len(parts) > 1:
            department = parts[1]

    page_text = _clean(soup.get_text(" ", strip=True))

    funding = ""
    m = re.search(r"(Funded PhD Project[^.]*|Self-Funded[^.]*|Competition Funded[^.]*|Funded PhD Programme[^.]*)", page_text, re.IGNORECASE)
    if m:
        funding = _clean(m.group(1))

    country = ""
    location = ""
    links = soup.find_all("a", href=True)
    countries = {
        "United Kingdom","Germany","Australia","China","Ireland","USA","United States","Canada","Sweden","Netherlands","France","Spain","Italy"
    }
    for a in links[:160]:
        t = _clean(a.get_text(" ", strip=True))
        if t in countries:
            country = t
            break

    if country:
        for a in links[:200]:
            t = _clean(a.get_text(" ", strip=True))
            if t and t != country and len(t) <= 40:
                if "/phds/" in a.get("href","") and t not in countries:
                    location = t
                    break

    deadline = ""
    m2 = re.search(r"\b(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b", page_text)
    if m2:
        deadline = _clean(m2.group(1))

    start_date = ""
    for h in soup.find_all(["h2","h3"], string=True):
        if "Start date" in h.get_text():
            nxt = h.find_next()
            if nxt:
                start_date = _clean(nxt.get_text(" ", strip=True))
            break

    eligibility = ""
    elig_header = None
    for h in soup.find_all(["h2","h3"], string=True):
        if "Eligibility" in h.get_text():
            elig_header = h
            break
    if elig_header:
        ul = elig_header.find_next("ul")
        if ul:
            bullets = [_clean(li.get_text(" ", strip=True)) for li in ul.find_all("li")]
            eligibility = "\n".join([b for b in bullets if b])

    apply_url = ""
    for a in soup.find_all("a", href=True):
        t = _clean(a.get_text(" ", strip=True)).lower()
        if "apply now" in t or "visit institution website" in t:
            apply_url = a["href"]
            if apply_url.startswith("/"):
                apply_url = base_url.rstrip("/") + apply_url
            break

    references: List[Tuple[str,str]] = []
    ref_header = None
    for h in soup.find_all(["h2","h3"], string=True):
        if _clean(h.get_text()).lower() == "references":
            ref_header = h
            break
    if ref_header:
        for a in ref_header.find_all_next("a", href=True, limit=60):
            href = a["href"]
            txt = _clean(a.get_text(" ", strip=True)) or href
            if href.startswith("/"):
                href = base_url.rstrip("/") + href
            if href.startswith("http"):
                references.append((href, txt))

    raw_text = _clean(soup.get_text("\n", strip=True))
    stipend = _extract_stipend(raw_text)

    return dict(
        title=title,
        university=university,
        department=department,
        country=country,
        location=location,
        funding=funding,
        deadline=deadline,
        start_date=start_date,
        eligibility=eligibility,
        stipend=stipend,
        apply_url=apply_url,
        references=references,
        raw_text=raw_text,
    )