from __future__ import annotations
import sqlite3
from dataclasses import dataclass

@dataclass(frozen=True)
class Listing:
    id: int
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
    references_json: str
    raw_text: str
    updated_at: str

def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn

def init(conn: sqlite3.Connection) -> None:
    conn.executescript(
        '''
        CREATE TABLE IF NOT EXISTS listings (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          url TEXT NOT NULL UNIQUE,
          title TEXT NOT NULL,
          university TEXT,
          department TEXT,
          country TEXT,
          location TEXT,
          funding TEXT,
          deadline TEXT,
          start_date TEXT,
          eligibility TEXT,
          stipend TEXT,
          apply_url TEXT,
          references_json TEXT,
          raw_text TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS meta (
          k TEXT PRIMARY KEY,
          v TEXT NOT NULL
        );
        '''
    )
    conn.commit()

def upsert_listing(
    conn: sqlite3.Connection,
    *,
    url: str,
    title: str,
    university: str,
    department: str,
    country: str,
    location: str,
    funding: str,
    deadline: str,
    start_date: str,
    eligibility: str,
    stipend: str,
    apply_url: str,
    references_json: str,
    raw_text: str,
    updated_at: str,
) -> None:
    conn.execute(
        '''
        INSERT INTO listings(url,title,university,department,country,location,funding,deadline,start_date,eligibility,stipend,apply_url,references_json,raw_text,updated_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(url) DO UPDATE SET
          title=excluded.title,
          university=excluded.university,
          department=excluded.department,
          country=excluded.country,
          location=excluded.location,
          funding=excluded.funding,
          deadline=excluded.deadline,
          start_date=excluded.start_date,
          eligibility=excluded.eligibility,
          stipend=excluded.stipend,
          apply_url=excluded.apply_url,
          references_json=excluded.references_json,
          raw_text=excluded.raw_text,
          updated_at=excluded.updated_at
        ''',
        (url, title, university, department, country, location, funding, deadline, start_date, eligibility, stipend, apply_url, references_json, raw_text, updated_at),
    )
    conn.commit()

def all_listings(conn: sqlite3.Connection) -> list[Listing]:
    cur = conn.execute(
        "SELECT id,url,title,COALESCE(university,''),COALESCE(department,''),COALESCE(country,''),COALESCE(location,''),"
        "COALESCE(funding,''),COALESCE(deadline,''),COALESCE(start_date,''),COALESCE(eligibility,''),COALESCE(stipend,''),"
        "COALESCE(apply_url,''),COALESCE(references_json,'[]'),raw_text,updated_at "
        "FROM listings ORDER BY updated_at DESC"
    )
    return [Listing(*row) for row in cur.fetchall()]

def count_listings(conn: sqlite3.Connection) -> int:
    cur = conn.execute("SELECT COUNT(*) FROM listings")
    return int(cur.fetchone()[0])