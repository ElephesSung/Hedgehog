from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from datetime import datetime, timezone

@dataclass
class ReportItem:
    url: str
    title: str
    university: str
    department: str
    country: str
    location: str
    funding: str
    deadline: str
    start_date: str
    eligibility: str
    stipend: str
    apply_url: str
    references: List[Tuple[str,str]]
    one_sentence_context: str
    key_points: List[str]
    score: float

def render_report(*, template_dir: Path, out_path: Path, lang: str, interest: str, query_terms: list[str], results: list[ReportItem]) -> None:
    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=select_autoescape(["html"]))
    tpl = env.get_template("report.html")
    html = tpl.render(
        title="BADGER PhD Report",
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        lang=lang,
        interest=interest,
        query_terms=query_terms,
        results=results,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")