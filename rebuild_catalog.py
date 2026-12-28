#!/usr/bin/env python3
"""
Пересборка data/catalog.json из data/sheets/*.json прямо внутри GitHub Actions
после ручных правок через веб-редактор admin.html.
Не требует SQLite или внешних библиотек — только стандартный Python 3.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SHEETS_DIR = DATA_DIR / "sheets"
CATALOG_PATH = DATA_DIR / "catalog.json"
RESEARCH_JSON_PATH = DATA_DIR / "research.json"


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


def render_research_index(site_root: Path, published: list[dict[str, Any]]) -> None:
    """Генерирует research/index.html из списка опубликованных исследований."""
    res_dir = site_root / "research"
    res_dir.mkdir(parents=True, exist_ok=True)
    cards_html = []
    for r in published:
        stats = "".join(f'<span class="research-stat-pill">{html.escape(str(s))}</span>' for s in (r.get("stats") or []))
        tags = "".join(f'<span class="tag-chip">#{html.escape(str(t))}</span>' for t in (r.get("tags") or []))
        kicker = html.escape(str(r.get("period") or "")) + (
            f" · {html.escape(str(r['edition']))}" if r.get("edition") else ""
        )
        cards_html.append(
            f"""<a class="research-card" href="{html.escape(str(r.get('file') or ''))}">
        <div class="research-kicker">{kicker}</div>
        <h2>{html.escape(str(r.get('title') or ''))}</h2>
        <p>{html.escape(str(r.get('subtitle') or ''))}</p>
        <div class="research-stats">{stats}</div>
        <div class="card-tags">{tags}</div>
        <div class="research-cta">Читать исследование со встроенными первоисточниками →</div>
      </a>"""
        )

    grid_body = (
        "".join(cards_html)
        if cards_html
        else '<div class="notice-banner">Аналитические разборы готовятся к публикации.</div>'
    )
    research_index_html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Аналитические разборы — Опаринский край в прессе</title>
  <meta name="description" content="Тематические историко-экономические исследования по материалам внешней прессы (Яндекс Архив, 1895–2023) и районной газеты «Опаринская искра» (1941–1959).">
  <link rel="stylesheet" href="../assets/archive.css">
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="../index.html">
        <strong>Опаринский край в прессе</strong>
        <span>1895–2023 · аналитические разборы</span>
      </a>
      <div class="nav-links">
        <a href="../index.html">Каталог заметок</a>
        <a href="../research-admin.html" title="Онлайн-редактор аналитических разборов">✎ Редактор обзоров</a>
        <a href="../admin.html" title="Онлайн-редактор газетных полос">Редактор полос</a>
        <a href="https://obmenok.github.io/iskra/">«Опаринская искра»</a>
        <a href="https://obmenok.github.io/">← Все вятские газеты</a>
        <button class="btn-tool" onclick="bumpFont(-1)" title="Уменьшить шрифт">A−</button>
        <button class="btn-tool" onclick="bumpFont(1)" title="Увеличить шрифт">A+</button>
        <button class="btn-tool" onclick="toggleTheme()" title="Светлая / тёмная тема">Тема</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <div class="kicker">Историко-экономические исследования · Двойная оптика</div>
      <h1>Аналитические разборы</h1>
      <p>Тематические очерки по истории Опаринского района, построенные на сопоставлении союзно-областной прессы (1895–2023) и сплошного массива районной газеты «Опаринская искра» (1941–1959) с прямой сверкой по сканам и встроенными текстами первоисточников.</p>
      <div class="stats-bar">
        <span>Опубликовано исследований: <b>{len(published)}</b></span>
        <span>Корпуса: <b>Яндекс Архив</b> + <b>«Опаринская искра»</b></span>
      </div>
    </section>

    <section class="research-grid">
      {grid_body}
    </section>

    <footer class="footer">
      <a href="../index.html">← Вернуться к каталогу газетных заметок</a> ·
      <a href="../research-admin.html">Редактор обзоров</a> ·
      <a href="https://obmenok.github.io/iskra/">Архив «Опаринской искры»</a> ·
      <a href="https://obmenok.github.io/">Цифровой архив вятской прессы</a>
    </footer>
  </main>

  <script src="../assets/common.js"></script>
</body>
</html>
"""
    (res_dir / "index.html").write_text(research_index_html, encoding="utf-8")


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

    all_research: list[dict[str, Any]] = []
    if RESEARCH_JSON_PATH.exists():
        try:
            loaded = json.loads(RESEARCH_JSON_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                all_research = loaded
        except Exception:
            all_research = []
    if not all_research:
        all_research = prev_cat.get("research") or []
    published_research = [r for r in all_research if isinstance(r, dict) and r.get("published", True) is not False]
    render_research_index(ROOT, published_research)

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
            "research_count": len(published_research),
        },
        "research": published_research,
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
