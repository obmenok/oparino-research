#!/usr/bin/env python3
"""
Пересборка data/catalog.json из data/sheets/*.json прямо внутри GitHub Actions
после ручных правок через веб-редактор admin.html.
Не требует SQLite или внешних библиотек — только стандартный Python 3.
"""

from __future__ import annotations

from datetime import datetime, timezone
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
SITE_PUBLIC_BASE = "https://obmenok.github.io/oparino-research"

KIND_META = {
    "article": ("Статья", "kind-article"),
    "note": ("Заметка", "kind-note"),
    "telegram": ("Телеграмма", "kind-telegram"),
    "decree": ("Указ / пост.", "kind-decree"),
    "photo": ("Фото", "kind-photo"),
    "ad": ("Объявление", "kind-ad"),
    "table": ("Сводка / таблица", "kind-table"),
    "list_mention": ("В списке", "kind-list"),
    "draft": ("Черновик OCR", "kind-draft"),
}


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
  <link rel="icon" href="../favicon.svg" type="image/svg+xml">
  <link rel="icon" href="../favicon.ico" sizes="any">
  <link rel="icon" href="../favicon-120x120.png" type="image/png" sizes="120x120">
  <link rel="apple-touch-icon" href="../apple-touch-icon.png">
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


def _format_inline_bold_html(escaped: str) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    s = re.sub(r"&lt;(b|strong)&gt;(.*?)&lt;/\1&gt;", r"<strong>\2</strong>", s, flags=re.I)
    return s


def _render_article_body_html(raw: str) -> str:
    if not raw:
        return ""
    parts = re.split(r"(<table[\s\S]*?</table>)", raw, flags=re.I)
    out: list[str] = []
    for part in parts:
        if not part:
            continue
        if re.match(r"^<table\b", part, flags=re.I):
            clean = re.sub(r'\son\w+="[^"]*"', "", part, flags=re.I)
            clean = re.sub(r"<script[\s\S]*?</script>", "", clean, flags=re.I)
            clean = re.sub(r"^<table\b", '<table class="article-table"', clean, count=1, flags=re.I)
            out.append(f'<div class="article-table-wrap">{clean}</div>')
        else:
            for para in re.split(r"\n{2,}", part):
                p = para.strip()
                if not p:
                    continue
                esc = _format_inline_bold_html(html.escape(p)).replace("\n", "<br>")
                out.append(f"<p>{esc}</p>")
    return "".join(out)


def render_static_seo_pages(site_root: Path, sheet_docs: list[dict[str, Any]]) -> int:
    """Генерирует индексируемые статические HTML-страницы s/{id8}.html + s/index.html для Яндекса и Google."""
    s_dir = site_root / "s"
    s_dir.mkdir(parents=True, exist_ok=True)
    active_files: set[str] = {"index.html"}
    by_year: dict[str, list[tuple[str, str, str]]] = {}

    for pos, d in enumerate(sheet_docs):
        sid = str(d.get("scan_id") or "")
        if len(sid) < 8:
            continue
        id8 = sid[:8]
        fname = f"{id8}.html"
        active_files.add(fname)

        pub = str(d.get("pub") or "")
        yr = d.get("year")
        date_ru = str(d.get("date_ru") or (str(yr) if yr else "без даты"))
        date_sort = str(d.get("date_sort") or "")
        issue = str(d.get("issue") or "")
        page = d.get("page")
        scan_url = str(d.get("scan_url") or "")
        archive_url = str(d.get("archive_url") or "")
        source_url = str(d.get("source_url") or "")
        prev_id = sheet_docs[pos - 1]["scan_id"][:8] if pos > 0 else ""
        next_id = sheet_docs[pos + 1]["scan_id"][:8] if pos + 1 < len(sheet_docs) else ""
        arts = d.get("articles") or []

        first_head = next((str(a.get("headline") or "").strip() for a in arts if a.get("headline")), "")
        sheet_label = f"{pub} · {date_ru}" + (f" · {issue}" if issue else "")
        page_title = (
            f"{first_head} — {pub}, {date_ru} | Опаринский край в прессе"
            if first_head
            else f"{pub}, {date_ru}" + (f", {issue}" if issue else "") + " — Опаринский край в прессе"
        )
        first_desc = next(
            (plain_excerpt(str(a.get("summary") or a.get("text") or ""), 220) for a in arts if (a.get("summary") or a.get("text"))),
            plain_excerpt(" ".join(d.get("snippets") or []), 220),
        )
        meta_desc = f"{pub}, {date_ru}" + (f", {issue}" if issue else "") + (f", с. {page}. " if page else ". ") + first_desc
        meta_desc = meta_desc[:300]
        canonical_url = f"{SITE_PUBLIC_BASE}/s/{fname}"

        by_year.setdefault(str(yr or "Без года"), []).append(
            (fname, f"{date_ru} · {pub}" + (f" ({issue}, с. {page})" if issue else (f" (с. {page})" if page else "")), first_head or f"Полоса {id8}")
        )

        # Статический HTML статей (индексируется Яндексом без JS!)
        articles_html_parts: list[str] = []
        ld_body_parts: list[str] = []
        for idx, a in enumerate(arts, 1):
            a_idx = a.get("idx") or idx
            k_label, k_cls = KIND_META.get(str(a.get("kind") or "note"), KIND_META["note"])
            rubric = f'<div class="card-rubric">{html.escape(str(a["rubric"]))}</div>' if a.get("rubric") else ""
            hl = html.escape(str(a.get("headline") or "(без заголовка)"))
            body_html = _render_article_body_html(str(a.get("text") or ""))
            author = f'<div class="article-author">— {html.escape(str(a["author"]))}</div>' if a.get("author") else ""
            tags = "".join(f'<span class="tag-chip">#{html.escape(str(t))}</span>' for t in (a.get("topics") or []))
            tags_html = f'<div class="card-tags" style="margin-top:8px">{tags}</div>' if tags else ""
            articles_html_parts.append(
                f"""<article class="article-item" id="card-a{a_idx}">
          <div class="article-head-row">
            <span class="kind-badge {k_cls}">{k_label}</span>
            <button class="btn-tool" data-locate="a{a_idx}" style="margin-left:auto">Найти на скане</button>
          </div>
          {rubric}
          <h2>{hl}</h2>
          {body_html}
          {author}
          {tags_html}
        </article>"""
            )
            ld_body_parts.append(plain_excerpt(str(a.get("text") or ""), 1500))

        if not articles_html_parts:
            snips = " ".join(str(x) for x in (d.get("snippets") or []))
            articles_html_parts.append(f'<article class="article-item"><p>{html.escape(snips)}</p></article>')

        ext_links = ""
        if archive_url:
            ext_links += f'<a class="btn-tool" href="{html.escape(archive_url)}" target="_blank" rel="noopener">Яндекс Архив ↗</a>'
        if source_url:
            ext_links += f'<a class="btn-tool" href="{html.escape(source_url)}" target="_blank" rel="noopener">НЭБ / Источник ↗</a>'

        prev_btn = (
            f'<a class="btn-tool" id="nav-prev" href="{prev_id}.html">← Пред. полоса</a>'
            if prev_id
            else '<a class="btn-tool" id="nav-prev" href="#" style="display:none">← Пред. полоса</a>'
        )
        next_btn = (
            f'<a class="btn-tool" id="nav-next" href="{next_id}.html">След. полоса →</a>'
            if next_id
            else '<a class="btn-tool" id="nav-next" href="#" style="display:none">След. полоса →</a>'
        )
        status_txt = f"выделено заметок: {len(arts)}" if arts else "черновик OCR Яндекса"
        if d.get("manual_edited"):
            status_txt += " · выверено вручную"

        ld_obj: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "NewsArticle",
            "headline": first_head or sheet_label,
            "description": meta_desc,
            "publisher": {"@type": "Organization", "name": pub or "Опаринский край в прессе"},
            "mainEntityOfPage": canonical_url,
            "inLanguage": "ru",
        }
        if re.match(r"^\d{4}-\d{2}-\d{2}$", date_sort):
            ld_obj["datePublished"] = date_sort
        if scan_url:
            ld_obj["image"] = scan_url
        if ld_body_parts:
            ld_obj["articleBody"] = "\n\n".join(ld_body_parts)[:4000]
        ld_json = json.dumps(ld_obj, ensure_ascii=False).replace("</", "<\\/")

        page_html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}">
  <link rel="canonical" href="{html.escape(canonical_url)}">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{html.escape(page_title)}">
  <meta property="og:description" content="{html.escape(meta_desc)}">
  <meta property="og:url" content="{html.escape(canonical_url)}">
  <link rel="icon" href="../favicon.svg" type="image/svg+xml">
  <link rel="icon" href="../favicon.ico" sizes="any">
  <link rel="icon" href="../favicon-120x120.png" type="image/png" sizes="120x120">
  <link rel="apple-touch-icon" href="../apple-touch-icon.png">
  <link rel="stylesheet" href="../assets/archive.css">
  <script type="application/ld+json">{ld_json}</script>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="../index.html">
        <strong>Опаринский край в прессе</strong>
        <span>← вернуться к каталогу</span>
      </a>
      <div class="nav-links">
        <a href="../research/index.html">Разборы</a>
        {prev_btn}
        {next_btn}
        <a class="btn-tool" id="nav-edit" href="../admin.html#{html.escape(sid)}" title="Открыть эту полосу в онлайн-редакторе">✎ Редактировать</a>
        <button class="btn-tool" onclick="bumpFont(-1)">A−</button>
        <button class="btn-tool" onclick="bumpFont(1)">A+</button>
        <button class="btn-tool" onclick="toggleTheme()">Тема</button>
      </div>
    </div>
  </header>

  <main class="wrap-wide">
    <div class="sheet-head">
      <div>
        <h1 id="sheet-title">{html.escape(sheet_label)}</h1>
        <div class="sheet-sub" id="sheet-sub">
          <span>Страница {html.escape(str(page or '?'))}</span>
          <span>Размер скана: {html.escape(str(d.get('width') or '?'))}×{html.escape(str(d.get('height') or '?'))} px</span>
          <span>Статус: {html.escape(status_txt)}</span>
        </div>
      </div>
      <div class="nav-links" id="ext-links">{ext_links}</div>
    </div>

    <div class="reader-grid">
      <section class="viewer-box" id="viewer-box">
        <div class="viewer-bar">
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button class="btn-tool active" id="tab-full">Вся полоса</button>
            <button class="btn-tool" id="tab-clips" style="display:none">Вырезки</button>
          </div>
          <div id="zoom-controls" style="display:flex;gap:5px;flex-wrap:wrap;align-items:center">
            <button class="btn-tool" id="z-out" title="Отдалить">−</button>
            <span id="z-label" style="min-width:44px;text-align:center">100%</span>
            <button class="btn-tool" id="z-in" title="Приблизить">+</button>
            <button class="btn-tool" id="z-fit">Подогнать</button>
            <button class="btn-tool" id="z-zones">Рамки</button>
            <a class="btn-tool" id="z-orig" href="{html.escape(scan_url or '#')}" target="_blank" rel="noopener">Оригинал ↗</a>
          </div>
        </div>
        <div class="viewer-stage" id="viewer-stage">
          <div class="scan-wrap" id="scan-wrap">
            <img id="scan-img" src="{html.escape(scan_url)}" alt="{html.escape(sheet_label)}" loading="eager">
            <svg class="scan-overlay" id="scan-svg" viewBox="0 0 1000 1000" preserveAspectRatio="none"></svg>
          </div>
        </div>
        <div class="clips-stage" id="clips-stage" style="display:none"></div>
      </section>

      <section class="text-box" id="text-box">
        {"".join(articles_html_parts)}
      </section>
    </div>
  </main>

  <script>window.STATIC_SHEET_ID = {json.dumps(sid)}; window.STATIC_BASE = "../";</script>
  <script src="../assets/common.js"></script>
  <script src="../assets/sheet.js"></script>
</body>
</html>
"""
        (s_dir / fname).write_text(page_html, encoding="utf-8")

    # Удаляем устаревшие HTML-файлы для отсеянных полос
    for old in s_dir.glob("*.html"):
        if old.name not in active_files:
            try:
                old.unlink()
            except Exception:
                pass

    # Генерируем статический хронологический указатель s/index.html для поисковых роботов и быстрого обзора
    yr_blocks: list[str] = []
    for yr_key in sorted(by_year.keys(), key=lambda x: (0, int(x)) if x.isdigit() else (1, 9999)):
        items = by_year[yr_key]
        lis = "".join(
            f'<li><a href="{html.escape(fn)}"><b>{html.escape(meta)}</b> — {html.escape(hl)}</a></li>'
            for fn, meta, hl in items
        )
        yr_blocks.append(f'<section id="y-{html.escape(yr_key)}"><h2>{html.escape(yr_key)} ({len(items)})</h2><ul>{lis}</ul></section>')

    idx_html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Полный хронологический указатель полос (1895–2000) — Опаринский край в прессе</title>
  <meta name="description" content="Хронологический указатель всех {len(sheet_docs)} оцифрованных и расшифрованных газетных полос архива «Опаринский край в прессе».">
  <link rel="canonical" href="{SITE_PUBLIC_BASE}/s/index.html">
  <link rel="icon" href="../favicon.svg" type="image/svg+xml">
  <link rel="icon" href="../favicon.ico" sizes="any">
  <link rel="icon" href="../favicon-120x120.png" type="image/png" sizes="120x120">
  <link rel="apple-touch-icon" href="../apple-touch-icon.png">
  <link rel="stylesheet" href="../assets/archive.css">
  <style>
    .idx-list section {{ background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 14px 18px; margin-bottom: 14px; }}
    .idx-list h2 {{ margin: 0 0 10px; font-size: 19px; color: var(--accent); }}
    .idx-list ul {{ margin: 0; padding-left: 18px; font-family: var(--font-sans); font-size: 13.5px; line-height: 1.55; }}
    .idx-list li {{ margin-bottom: 4px; }}
    .idx-list a {{ text-decoration: none; }}
    .idx-list a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="../index.html">
        <strong>Опаринский край в прессе</strong>
        <span>Хронологический указатель полос</span>
      </a>
      <div class="nav-links">
        <a href="../index.html">Интерактивный поиск</a>
        <a href="../research/index.html">Аналитические разборы</a>
        <a href="https://obmenok.github.io/iskra/">«Опаринская искра»</a>
        <a href="https://obmenok.github.io/">← Все вятские газеты</a>
      </div>
    </div>
  </header>
  <main class="wrap idx-list">
    <section class="hero">
      <h1>Полный хронологический указатель полос ({len(sheet_docs)})</h1>
      <p>Прямые статические страницы всех расшифрованных полос архива «Опаринский край в прессе» (1895–2000 гг.).</p>
    </section>
    {"".join(yr_blocks)}
  </main>
  <script src="../assets/common.js"></script>
</body>
</html>
"""
    (s_dir / "index.html").write_text(idx_html, encoding="utf-8")
    return len(active_files) - 1


def render_sitemap_xml(
    site_root: Path,
    published_research: list[dict[str, Any]],
    sheet_docs: list[dict[str, Any]],
) -> int:
    """Генерирует sitemap.xml для Яндекс Вебмастера и Google Search Console."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls: list[tuple[str, str, str]] = [
        (f"{SITE_PUBLIC_BASE}/", today, "1.0"),
        (f"{SITE_PUBLIC_BASE}/research/index.html", today, "1.0"),
    ]
    for r in published_research:
        fn = str(r.get("file") or "").strip()
        if fn:
            urls.append((f"{SITE_PUBLIC_BASE}/research/{fn}", today, "1.0"))
    urls.append((f"{SITE_PUBLIC_BASE}/s/index.html", today, "0.9"))

    for d in sheet_docs:
        sid = str(d.get("scan_id") or "")
        if len(sid) < 8:
            continue
        upd = str(d.get("updated_at") or "")[:10]
        lastmod = upd if re.match(r"^\d{4}-\d{2}-\d{2}$", upd) else ""
        urls.append((f"{SITE_PUBLIC_BASE}/s/{sid[:8]}.html", lastmod, "0.8"))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lm, prio in urls:
        lm_tag = f"<lastmod>{lm}</lastmod>" if lm else ""
        lines.append(f"  <url><loc>{html.escape(loc)}</loc>{lm_tag}<priority>{prio}</priority></url>")
    lines.append("</urlset>\n")
    (site_root / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")
    return len(urls)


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
    seo_pages = render_static_seo_pages(ROOT, sheet_docs)
    sitemap_urls = render_sitemap_xml(ROOT, published_research, sheet_docs)
    catalog["stats"]["seo_pages"] = seo_pages
    catalog["stats"]["sitemap_urls"] = sitemap_urls
    return catalog["stats"]


if __name__ == "__main__":
    st = rebuild()
    print(
        f"Rebuilt data/catalog.json: {st['sheets_count']} sheets, {st['articles_count']} articles, "
        f"{st['research_count']} studies, {st['seo_pages']} static SEO pages, {st['sitemap_urls']} sitemap URLs."
    )
