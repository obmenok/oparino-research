#!/usr/bin/env python3
"""
Пересборка data/catalog.json из data/sheets/*.json прямо внутри GitHub Actions
после ручных правок через веб-редактор admin.html.
Не требует SQLite или внешних библиотек — только стандартный Python 3.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SHEETS_DIR = DATA_DIR / "sheets"
CATALOG_PATH = DATA_DIR / "catalog.json"


def era_code(year: int | None) -> str:
    if year is None:
        return "other"
    if year <= 1917:
        return "1895-1917"
    if year <= 1928:
        return "1918-1928"
    if year <= 1936:
        return "1929-1936"
    if year <= 1940:
        return "1937-1940"
    if year <= 1945:
        return "1941-1945"
    return "1946-2023"


def plain_excerpt(text: str, limit: int = 280) -> str:
    s = re.sub(r"<[^>]+>", " ", text or "")
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit]


def rebuild() -> dict[str, Any]:
    prev_cat: dict[str, Any] = {}
    if CATALOG_PATH.exists():
        try:
            prev_cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        except Exception:
            prev_cat = {}

    sheet_docs: list[dict[str, Any]] = []
    for jf in sorted(SHEETS_DIR.glob("*.json")):
        try:
            doc = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:
            continue
        if doc.get("is_relevant") is False:
            continue
        sheet_docs.append(doc)

    # Стабильная хронологическая сортировка
    sheet_docs.sort(
        key=lambda d: (
            d.get("year") if isinstance(d.get("year"), int) else 9999,
            str(d.get("date_sort") or ""),
            str(d.get("pub") or ""),
            int(d.get("page") or 0),
            str(d.get("scan_id") or ""),
        )
    )

    catalog_articles: list[dict[str, Any]] = []
    catalog_sheets: list[dict[str, Any]] = []
    pub_stats: dict[str, dict[str, Any]] = {}
    year_stats: dict[int, dict[str, Any]] = {}

    for d in sheet_docs:
        sid = d["scan_id"]
        pub = d.get("pub") or ""
        yr = d.get("year")
        date_ru = d.get("date_ru") or (str(yr) if yr else "без даты")
        date_sort = d.get("date_sort") or (f"{yr:04d}-00-00" if isinstance(yr, int) else "9999-00-00")
        issue = d.get("issue") or ""
        page = d.get("page")
        s_arts = d.get("articles") or []

        ps = pub_stats.setdefault(
            pub, {"name": pub, "sheets": 0, "ext_sheets": 0, "articles": 0, "min_year": 9999, "max_year": 0}
        )
        ps["sheets"] += 1
        if s_arts:
            ps["ext_sheets"] += 1
            ps["articles"] += len(s_arts)
        if isinstance(yr, int):
            ps["min_year"] = min(ps["min_year"], yr)
            ps["max_year"] = max(ps["max_year"], yr)
            ys = year_stats.setdefault(yr, {"year": yr, "sheets": 0, "ext_sheets": 0, "articles": 0, "pubs_set": set()})
            ys["sheets"] += 1
            ys["pubs_set"].add(pub)
            if s_arts:
                ys["ext_sheets"] += 1
                ys["articles"] += len(s_arts)

        for idx, a in enumerate(s_arts, 1):
            catalog_articles.append(
                {
                    "scan_id": sid,
                    "idx": a.get("idx") or idx,
                    "pub": pub,
                    "year": yr,
                    "era": era_code(yr),
                    "date_ru": date_ru,
                    "date_sort": date_sort,
                    "issue": issue,
                    "page": page,
                    "kind": a.get("kind") or "note",
                    "rubric": a.get("rubric") or "",
                    "headline": a.get("headline") or "",
                    "author": a.get("author") or "",
                    "summary": a.get("summary") or "",
                    "excerpt": plain_excerpt(a.get("text") or ""),
                    "topics": a.get("topics") or [],
                    "clip": a.get("clip") or "",
                }
            )

        catalog_sheets.append(
            {
                "scan_id": sid,
                "pub": pub,
                "year": yr,
                "era": era_code(yr),
                "date_ru": date_ru,
                "date_sort": date_sort,
                "issue": issue,
                "page": page,
                "ext_count": len(s_arts),
                "manual_edited": bool(d.get("manual_edited")),
                "headlines": [a.get("headline") for a in s_arts if a.get("headline")][:3],
                "thumb_clip": next((a.get("clip") for a in s_arts if a.get("clip")), ""),
                "snippet": " || ".join(d.get("snippets") or [])[:260],
            }
        )

    pubs_list = sorted(pub_stats.values(), key=lambda x: (-x["sheets"], x["name"]))
    for p in pubs_list:
        if p["min_year"] > p["max_year"]:
            p["min_year"] = None
            p["max_year"] = None

    years_list = [
        {
            "year": yr,
            "sheets": year_stats[yr]["sheets"],
            "ext_sheets": year_stats[yr]["ext_sheets"],
            "articles": year_stats[yr]["articles"],
            "pubs": len(year_stats[yr]["pubs_set"]),
        }
        for yr in sorted(year_stats.keys())
    ]

    catalog = {
        "repo": prev_cat.get("repo", "obmenok/oparino-research"),
        "branch": prev_cat.get("branch", "main"),
        "stats": {
            "sheets_count": len(catalog_sheets),
            "extracted_sheets": sum(1 for s in catalog_sheets if s["ext_count"] > 0),
            "articles_count": len(catalog_articles),
            "pubs_count": len(pubs_list),
            "min_year": years_list[0]["year"] if years_list else None,
            "max_year": years_list[-1]["year"] if years_list else None,
            "research_count": len(prev_cat.get("research") or []),
        },
        "research": prev_cat.get("research") or [],
        "pubs": pubs_list,
        "years": years_list,
        "articles": catalog_articles,
        "sheets": catalog_sheets,
    }
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    return catalog["stats"]


if __name__ == "__main__":
    st = rebuild()
    print(f"Rebuilt data/catalog.json: {st['sheets_count']} sheets, {st['articles_count']} articles, {st['research_count']} studies.")
