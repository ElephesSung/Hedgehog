from __future__ import annotations
import argparse
import asyncio
from pathlib import Path
from datetime import datetime, timezone
import time

from .config import load_settings
from . import db as dbm
from .fetch import get_bytes, get_text
from .sitemap import parse_sitemap_urls, filter_project_urls
from .parse import extract_listing_fields
from .retrieve import rank_by_tfidf
from .llm import derive_query_terms, enrich_listing
from .report import ReportItem, render_report
from .mail import send_html_email

SITEMAP_PROJECTS = "https://www.findaphd.com/sitemap.ashx?sitemap-projects-0.xml.gz"
BASE_URL = "https://www.findaphd.com"

def main() -> None:
    p = argparse.ArgumentParser(prog="badger")
    sub = p.add_subparsers(dest="cmd", required=True)

    s0 = sub.add_parser("build-index")
    s0.add_argument("--max-projects", type=int, default=None)
    s0.add_argument("--rate-limit", type=float, default=None)

    s1 = sub.add_parser("report")
    s1.add_argument("--interest-file", required=True)
    s1.add_argument("--lang", default="en")
    s1.add_argument("--top-k", type=int, default=25)
    s1.add_argument("--out", default="./reports/report.html")
    s1.add_argument("--enrich", action="store_true", help="Call LLM per result for richer bullets (slower)")

    s2 = sub.add_parser("send-email")
    s2.add_argument("--to", required=True)
    s2.add_argument("--subject", default="[BADGER] PhD report")
    s2.add_argument("--html", required=True)

    args = p.parse_args()
    st = load_settings()

    conn = dbm.connect(st.db_path)
    dbm.init(conn)

    if args.cmd == "build-index":
        max_projects = args.max_projects if args.max_projects is not None else st.max_projects_default
        rate = args.rate_limit if args.rate_limit is not None else st.rate_limit_seconds_default
        asyncio.run(build_index(conn, st, max_projects=max_projects, rate_limit=rate))
        print(f"Done. Listings in DB: {dbm.count_listings(conn)}")
        return

    if args.cmd == "report":
        interest = Path(args.interest_file).read_text(encoding="utf-8").strip()
        asyncio.run(make_report(conn, st, interest=interest, lang=args.lang, top_k=args.top_k, out=args.out, enrich=args.enrich))
        print(f"Wrote report to: {args.out}")
        return

    if args.cmd == "send-email":
        if not st.smtp_host:
            raise SystemExit("SMTP_HOST is empty in .env. Set SMTP settings or skip emailing.")
        send_html_email(
            host=st.smtp_host,
            port=st.smtp_port,
            user=st.smtp_user,
            password=st.smtp_pass,
            mail_from=st.smtp_from,
            tls=st.smtp_tls,
            to_addr=args.to,
            subject=args.subject,
            html_path=args.html,
        )
        print("Email sent.")
        return

async def build_index(conn, st, *, max_projects: int, rate_limit: float) -> None:
    gz = await get_bytes(SITEMAP_PROJECTS, user_agent=st.user_agent)
    urls = filter_project_urls(parse_sitemap_urls(gz))[:max_projects]

    for i, url in enumerate(urls, start=1):
        try:
            html = await get_text(url, user_agent=st.user_agent)
            fields = extract_listing_fields(html, base_url=BASE_URL)
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            dbm.upsert_listing(
                conn,
                url=url,
                title=fields.get("title","") or "",
                university=fields.get("university","") or "",
                department=fields.get("department","") or "",
                country=fields.get("country","") or "",
                location=fields.get("location","") or "",
                funding=fields.get("funding","") or "",
                deadline=fields.get("deadline","") or "",
                start_date=fields.get("start_date","") or "",
                eligibility=fields.get("eligibility","") or "",
                stipend=fields.get("stipend","") or "",
                apply_url=fields.get("apply_url","") or "",
                references_json=__import__("json").dumps(fields.get("references", []) or [], ensure_ascii=False),
                raw_text=fields.get("raw_text","") or "",
updated_at=now,
            )
            print(f"[{i}/{len(urls)}] indexed: {fields.get('title','')[:80]}")
        except Exception as e:
            print(f"[{i}/{len(urls)}] failed: {url} :: {e}")
        time.sleep(max(rate_limit, 0.2))

async def make_report(conn, st, *, interest: str, lang: str, top_k: int, out: str, enrich: bool) -> None:
    listings = dbm.all_listings(conn)
    if not listings:
        raise SystemExit("No listings in DB. Run: badger build-index ...")

    query_terms = await derive_query_terms(st.ollama_url, st.ollama_model, interest)
    query = " ".join(query_terms) if query_terms else interest

    texts = [f"{l.title}\n{l.university}\n{l.department}\n{l.country}\n{l.funding}\n{l.raw_text}" for l in listings]
    ranked = rank_by_tfidf(texts, query, top_k=top_k)

    template_dir = Path("/app/templates") if Path("/app/templates").exists() else (Path(__file__).resolve().parents[1] / "templates")
    results = []

    for s in ranked:
        l = listings[s.idx]
        one_sentence = ""
        key_points = []
        eligibility = l.eligibility
        if enrich:
            extra = await enrich_listing(st.ollama_url, st.ollama_model, lang, l.raw_text[:12000])
            one_sentence = extra.get("one_sentence_context","") or ""
            key_points = [str(x) for x in (extra.get("key_points") or [])][:12]
            eligibility = extra.get("admission_criteria","") or eligibility

        results.append(
            ReportItem(
                url=l.url,
                title=l.title,
                university=l.university,
                department=l.department,
                country=l.country,
                location=l.location,
                funding=l.funding,
                deadline=l.deadline,
                start_date=l.start_date,
                eligibility=eligibility,
                stipend=l.stipend,
                apply_url=l.apply_url,
                references=__import__('json').loads(l.references_json or '[]'),
                one_sentence_context=one_sentence,
                key_points=key_points,
                score=s.score,
            )
        )

    render_report(
        template_dir=template_dir,
        out_path=Path(out),
        lang=lang,
        interest=interest,
        query_terms=query_terms,
        results=results,
    )