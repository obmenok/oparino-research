(async function() {
  const PAGE_SIZE = 30;
  let DATA = null;
  let state = {
    mode: 'articles',
    q: '',
    era: '',
    pub: '',
    year: '',
    kind: '',
    sort: 'extracted_first',
    page: 1
  };

  const els = {
    stats: document.getElementById('stats-bar'),
    tabs: document.getElementById('mode-tabs'),
    filters: document.getElementById('filters-panel'),
    q: document.getElementById('q-input'),
    era: document.getElementById('era-select'),
    pub: document.getElementById('pub-select'),
    sort: document.getElementById('sort-select'),
    reset: document.getElementById('btn-reset'),
    kindPills: document.getElementById('kind-pills'),
    meta: document.getElementById('results-meta'),
    content: document.getElementById('content-area'),
    pager: document.getElementById('pager')
  };

  function readHash() {
    const p = new URLSearchParams(location.hash.replace(/^#/, ''));
    if (p.get('mode')) state.mode = p.get('mode');
    if (p.get('q') !== null) state.q = p.get('q');
    if (p.get('era') !== null) state.era = p.get('era');
    if (p.get('pub') !== null) state.pub = p.get('pub');
    if (p.get('year') !== null) state.year = p.get('year');
    if (p.get('kind') !== null) state.kind = p.get('kind');
    if (p.get('sort')) state.sort = p.get('sort');
    if (p.get('page')) state.page = Math.max(1, parseInt(p.get('page'), 10) || 1);
  }

  function writeHash() {
    const p = new URLSearchParams();
    if (state.mode !== 'articles') p.set('mode', state.mode);
    if (state.q) p.set('q', state.q);
    if (state.era) p.set('era', state.era);
    if (state.pub) p.set('pub', state.pub);
    if (state.year) p.set('year', state.year);
    if (state.kind) p.set('kind', state.kind);
    if (state.sort !== 'extracted_first') p.set('sort', state.sort);
    if (state.page > 1) p.set('page', String(state.page));
    const h = p.toString();
    history.replaceState(null, '', h ? '#' + h : location.pathname);
  }

  function highlightText(txt, q) {
    const safe = escHtml(txt || '');
    if (!q) return safe;
    const words = q.trim().split(/\s+/).filter(w => w.length >= 2);
    if (!words.length) return safe;
    const re = new RegExp('(' + words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'gi');
    return safe.replace(re, '<mark>$1</mark>');
  }

  function matchesQuery(haystack, q) {
    if (!q) return true;
    const low = haystack.toLowerCase();
    return q.toLowerCase().split(/\s+/).filter(Boolean).every(tok => low.includes(tok));
  }

  function syncControls() {
    els.q.value = state.q;
    els.era.value = state.era;
    els.pub.value = state.pub;
    els.sort.value = state.sort;
    els.tabs.querySelectorAll('.mode-tab').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.mode === state.mode);
    });
    els.kindPills.querySelectorAll('.pill').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.kind === state.kind);
    });
    els.filters.style.display = (state.mode === 'pubs' || state.mode === 'years' || state.mode === 'research') ? 'none' : '';
    els.kindPills.style.display = (state.mode === 'articles') ? 'flex' : 'none';
  }

  function renderResearchMode() {
    const list = DATA.research || [];
    els.meta.innerHTML = `<span>Аналитических разборов: ${list.length}</span><span style="display:inline-flex;gap:8px;flex-wrap:wrap"><a class="btn-tool" href="research-admin.html">✎ Редактор обзоров</a><a class="btn-tool" href="research/index.html">Открыть отдельный раздел ↗</a></span>`;
    els.pager.innerHTML = '';
    if (!list.length) {
      els.content.innerHTML = `<div class="notice-banner">Аналитические разборы готовятся к публикации.</div>`;
      return;
    }
    els.content.innerHTML = '<div class="research-grid">' + list.map(r => {
      const stats = (r.stats || []).map(s => `<span class="research-stat-pill">${escHtml(s)}</span>`).join('');
      const tags = (r.tags || []).map(t => `<span class="tag-chip">#${escHtml(t)}</span>`).join('');
      return `<a class="research-card" href="research/${escHtml(r.file)}">
        <div class="research-kicker">${escHtml(r.period || '')}${r.edition ? ' · ' + escHtml(r.edition) : ''}</div>
        <h3>${escHtml(r.title)}</h3>
        <p>${escHtml(r.subtitle || '')}</p>
        <div class="research-stats">${stats}</div>
        <div class="card-tags">${tags}</div>
        <div class="research-cta">Читать исследование со встроенными первоисточниками →</div>
      </a>`;
    }).join('') + '</div>';
  }

  function renderPubsGrid() {
    els.meta.textContent = `Газет и изданий в архиве: ${DATA.pubs.length}`;
    els.pager.innerHTML = '';
    const html = DATA.pubs.map(p => {
      const pct = p.sheets ? Math.round((p.ext_sheets / p.sheets) * 100) : 0;
      return `<button class="stat-card" data-pick-pub="${escHtml(p.name)}">
        <div class="big">${escHtml(p.name)}</div>
        <div class="meta">${p.min_year || '?'}–${p.max_year || '?'} · полос: <b>${p.sheets}</b></div>
        <div class="meta">выделено заметок: <b>${p.articles}</b> (разобрано ${p.ext_sheets}/${p.sheets})</div>
        <div class="bar"><span style="width:${pct}%"></span></div>
      </button>`;
    }).join('');
    els.content.innerHTML = `<div class="grid-cards">${html}</div>`;
    els.content.querySelectorAll('[data-pick-pub]').forEach(btn => {
      btn.addEventListener('click', () => {
        state.pub = btn.dataset.pickPub;
        state.year = '';
        state.mode = 'sheets';
        state.page = 1;
        render();
      });
    });
  }

  function renderYearsGrid() {
    els.meta.textContent = `Охвачено лет: ${DATA.years.length}`;
    els.pager.innerHTML = '';
    const html = DATA.years.map(y => {
      const pct = y.sheets ? Math.round((y.ext_sheets / y.sheets) * 100) : 0;
      return `<button class="stat-card" data-pick-year="${y.year}">
        <div class="yr-big">${y.year}</div>
        <div class="meta">полос: <b>${y.sheets}</b> · газет: ${y.pubs}</div>
        <div class="meta">выделено заметок: <b>${y.articles}</b> (${pct}%)</div>
        <div class="bar"><span style="width:${pct}%"></span></div>
      </button>`;
    }).join('');
    els.content.innerHTML = `<div class="grid-cards">${html}</div>`;
    els.content.querySelectorAll('[data-pick-year]').forEach(btn => {
      btn.addEventListener('click', () => {
        state.year = btn.dataset.pickYear;
        state.pub = '';
        state.era = '';
        state.mode = 'sheets';
        state.page = 1;
        render();
      });
    });
  }

  function renderPager(totalPages) {
    if (totalPages <= 1) { els.pager.innerHTML = ''; return; }
    let html = '';
    if (state.page > 1) html += `<button class="btn-tool" data-pg="${state.page - 1}">← Назад</button>`;
    const start = Math.max(1, state.page - 3);
    const end = Math.min(totalPages, state.page + 3);
    if (start > 1) html += `<button class="btn-tool" data-pg="1">1</button><span>…</span>`;
    for (let i = start; i <= end; i++) {
      html += `<button class="btn-tool ${i === state.page ? 'active' : ''}" data-pg="${i}">${i}</button>`;
    }
    if (end < totalPages) html += `<span>…</span><button class="btn-tool" data-pg="${totalPages}">${totalPages}</button>`;
    if (state.page < totalPages) html += `<button class="btn-tool" data-pg="${state.page + 1}">Вперёд →</button>`;
    els.pager.innerHTML = html;
    els.pager.querySelectorAll('[data-pg]').forEach(b => {
      b.addEventListener('click', () => {
        state.page = parseInt(b.dataset.pg, 10);
        render();
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    });
  }

  function renderArticlesMode() {
    const storyKinds = new Set(['article', 'note', 'telegram', 'decree', 'photo', 'ad']);
    let list = DATA.articles.filter(a => {
      if (state.era && a.era !== state.era) return false;
      if (state.pub && a.pub !== state.pub) return false;
      if (state.year && String(a.year) !== String(state.year)) return false;
      if (state.kind === 'stories' && !storyKinds.has(a.kind)) return false;
      if (state.kind && state.kind !== 'stories' && a.kind !== state.kind) return false;
      if (state.q) {
        const hay = [a.headline, a.rubric, a.summary, a.excerpt, a.pub, a.date_ru, (a.topics || []).join(' '), a.author].join(' ');
        if (!matchesQuery(hay, state.q)) return false;
      }
      return true;
    });

    if (state.sort === 'date_desc') list.sort((a, b) => (b.date_sort || '').localeCompare(a.date_sort || ''));
    else list.sort((a, b) => (a.date_sort || '').localeCompare(b.date_sort || ''));

    const total = list.length;
    const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;
    const slice = list.slice((state.page - 1) * PAGE_SIZE, state.page * PAGE_SIZE);

    let metaTxt = `Найдено выделенных материалов: ${total}`;
    if (state.year) metaTxt += ` · Год: ${state.year}`;
    if (state.pub) metaTxt += ` · Газета: ${state.pub}`;
    els.meta.innerHTML = `<span>${escHtml(metaTxt)}</span>` + (state.year ? `<button class="btn-tool" id="clr-yr">Убрать год ${escHtml(state.year)} ×</button>` : '');
    const cy = document.getElementById('clr-yr');
    if (cy) cy.onclick = () => { state.year = ''; state.page = 1; render(); };

    if (!slice.length) {
      els.content.innerHTML = `<div class="notice-banner">По этим фильтрам выделенных заметок пока нет. Переключитесь на вкладку «Все полосы архива» или запустите <code>python -u extract_articles.py</code> для разбора новых полос.</div>`;
      els.pager.innerHTML = '';
      return;
    }

    els.content.innerHTML = '<div class="feed">' + slice.map(a => {
      const [kLabel, kCls] = KIND_META[a.kind] || KIND_META.note;
      const thumb = a.clip ? `<div class="card-thumb-wrap"><img src="${escHtml(a.clip)}" loading="lazy" alt=""></div>` : '';
      const rubric = a.rubric ? `<div class="card-rubric">${highlightText(a.rubric, state.q)}</div>` : '';
      const tags = (a.topics || []).map(t => `<span class="tag-chip">#${escHtml(t)}</span>`).join('');
      const bodyTxt = a.summary || a.excerpt || '';
      return `<a class="feed-card is-extracted ${a.clip ? '' : 'no-thumb'}" href="s/${encodeURIComponent(a.scan_id.slice(0, 8))}.html?art=${a.idx}">
        ${thumb}
        <div>
          <div class="card-top">
            <span class="kind-badge ${kCls}">${kLabel}</span>
            <span class="card-pub">${escHtml(a.pub)}</span>
            <span>${escHtml(a.date_ru)}${a.issue ? ' · ' + escHtml(a.issue) : ''}${a.page ? ', с. ' + a.page : ''}</span>
          </div>
          ${rubric}
          <h3 class="card-title">${highlightText(a.headline || '(без заголовка)', state.q)}</h3>
          <p class="card-excerpt">${highlightText(bodyTxt, state.q)}</p>
          <div class="card-tags">${tags}</div>
        </div>
      </a>`;
    }).join('') + '</div>';
    renderPager(totalPages);
  }

  function renderSheetsMode() {
    let list = DATA.sheets.filter(s => {
      if (state.era && s.era !== state.era) return false;
      if (state.pub && s.pub !== state.pub) return false;
      if (state.year && String(s.year) !== String(state.year)) return false;
      if (state.q) {
        const hay = [s.pub, s.date_ru, s.issue, s.snippet, (s.headlines || []).join(' ')].join(' ');
        if (!matchesQuery(hay, state.q)) return false;
      }
      return true;
    });

    if (state.sort === 'date_desc') {
      list.sort((a, b) => (b.date_sort || '').localeCompare(a.date_sort || ''));
    } else if (state.sort === 'date_asc') {
      list.sort((a, b) => (a.date_sort || '').localeCompare(b.date_sort || ''));
    } else {
      list.sort((a, b) => (b.ext_count - a.ext_count) || (a.date_sort || '').localeCompare(b.date_sort || ''));
    }

    const total = list.length;
    const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;
    const slice = list.slice((state.page - 1) * PAGE_SIZE, state.page * PAGE_SIZE);

    let metaTxt = `Показано полос: ${total}`;
    if (state.year) metaTxt += ` · Год: ${state.year}`;
    if (state.pub) metaTxt += ` · Газета: ${state.pub}`;
    els.meta.innerHTML = `<span>${escHtml(metaTxt)}</span>` + (state.year ? `<button class="btn-tool" id="clr-yr">Убрать год ${escHtml(state.year)} ×</button>` : '');
    const cy = document.getElementById('clr-yr');
    if (cy) cy.onclick = () => { state.year = ''; state.page = 1; render(); };

    els.content.innerHTML = '<div class="feed">' + slice.map(s => {
      const hasExt = s.ext_count > 0;
      const thumb = s.thumb_clip ? `<div class="card-thumb-wrap"><img src="${escHtml(s.thumb_clip)}" loading="lazy" alt=""></div>` : '';
      const badge = hasExt
        ? `<span class="kind-badge kind-photo">Выделено: ${s.ext_count}</span>`
        : `<span class="kind-badge kind-draft">Черновик OCR</span>`;
      const title = hasExt && s.headlines && s.headlines.length
        ? s.headlines.join(' · ')
        : `${s.pub}, ${s.date_ru}${s.issue ? ', ' + s.issue : ''}, с. ${s.page || '?'}`;
      return `<a class="feed-card ${hasExt ? 'is-extracted' : ''} ${s.thumb_clip ? '' : 'no-thumb'}" href="s/${encodeURIComponent(s.scan_id.slice(0, 8))}.html">
        ${thumb}
        <div>
          <div class="card-top">
            ${badge}
            <span class="card-pub">${escHtml(s.pub)}</span>
            <span>${escHtml(s.date_ru)}${s.issue ? ' · ' + escHtml(s.issue) : ''}${s.page ? ', с. ' + s.page : ''}</span>
          </div>
          <h3 class="card-title">${highlightText(title, state.q)}</h3>
          <p class="card-excerpt">${highlightText(s.snippet || '', state.q)}</p>
        </div>
      </a>`;
    }).join('') + '</div>';
    renderPager(totalPages);
  }

  function render() {
    syncControls();
    writeHash();
    if (state.mode === 'pubs') renderPubsGrid();
    else if (state.mode === 'years') renderYearsGrid();
    else if (state.mode === 'research') renderResearchMode();
    else if (state.mode === 'sheets') renderSheetsMode();
    else renderArticlesMode();
  }

  try {
    const resp = await fetch('data/catalog.json');
    DATA = await resp.json();
  } catch (e) {
    els.stats.textContent = 'Не удалось загрузить data/catalog.json. Откройте сайт через веб-сервер.';
    return;
  }

  const st = DATA.stats;
  els.stats.innerHTML = `
    <span>Выделено целых заметок: <b>${st.articles_count}</b></span>
    <span>Разобрано полос: <b>${st.extracted_sheets}</b> / ${st.sheets_count}</span>
    <span>Газет и журналов: <b>${st.pubs_count}</b></span>
    <span>Годы: <b>${st.min_year}–${st.max_year}</b></span>
    ${(DATA.research && DATA.research.length) ? `<span>Аналитических разборов: <b>${DATA.research.length}</b></span>` : ''}
  `;
  document.getElementById('cnt-articles').textContent = `(${st.articles_count})`;
  document.getElementById('cnt-sheets').textContent = `(${st.sheets_count})`;
  document.getElementById('cnt-pubs').textContent = `(${st.pubs_count})`;
  document.getElementById('cnt-years').textContent = `(${DATA.years.length})`;
  const cntRes = document.getElementById('cnt-research');
  if (cntRes) cntRes.textContent = `(${(DATA.research || []).length})`;

  DATA.pubs.forEach(p => {
    const opt = document.createElement('option');
    opt.value = p.name;
    opt.textContent = `${p.name} (${p.sheets})`;
    els.pub.appendChild(opt);
  });

  if (st.articles_count === 0) state.mode = 'sheets';
  readHash();

  let timer = null;
  els.q.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(() => { state.q = els.q.value.trim(); state.page = 1; render(); }, 180);
  });
  els.era.addEventListener('change', () => { state.era = els.era.value; state.year = ''; state.page = 1; render(); });
  els.pub.addEventListener('change', () => { state.pub = els.pub.value; state.page = 1; render(); });
  els.sort.addEventListener('change', () => { state.sort = els.sort.value; state.page = 1; render(); });
  els.reset.addEventListener('click', () => {
    state.q = ''; state.era = ''; state.pub = ''; state.year = ''; state.kind = ''; state.page = 1;
    render();
  });
  els.tabs.querySelectorAll('.mode-tab').forEach(btn => {
    btn.addEventListener('click', () => { state.mode = btn.dataset.mode; state.page = 1; render(); });
  });
  els.kindPills.querySelectorAll('.pill').forEach(btn => {
    btn.addEventListener('click', () => { state.kind = btn.dataset.kind; state.page = 1; render(); });
  });

  render();
})();
