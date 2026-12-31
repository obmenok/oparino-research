(async function() {
  const qs = new URLSearchParams(location.search);
  const isStatic = Boolean(window.STATIC_SHEET_ID);
  const base = window.STATIC_BASE || '';
  const scanId = window.STATIC_SHEET_ID || qs.get('id') || '';
  const hashArtMatch = (location.hash || '').match(/^(?:#card-a|#art-)(\d+)$/);
  const focusArt = parseInt(qs.get('art') || (hashArtMatch ? hashArtMatch[1] : '0'), 10);
  if (!scanId) {
    document.getElementById('sheet-title').textContent = 'Не указан идентификатор полосы';
    return;
  }

  let data;
  try {
    const resp = await fetch(`${base}data/sheets/${encodeURIComponent(scanId.slice(0, 8))}.json`);
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    data = await resp.json();
  } catch (e) {
    if (!isStatic) document.getElementById('sheet-title').textContent = 'Полоса не найдена (' + scanId + ')';
    return;
  }

  if (!isStatic) document.title = `${data.pub}, ${data.date_ru} — Опаринский край в прессе`;
  document.getElementById('sheet-title').textContent = `${data.pub} · ${data.date_ru}${data.issue ? ' · ' + data.issue : ''}`;
  document.getElementById('sheet-sub').innerHTML = `
    <span>Страница ${data.page || '?'}</span>
    <span>Размер скана: ${data.width || '?'}×${data.height || '?'} px</span>
    <span>Статус: ${data.articles.length ? 'выделено заметок: ' + data.articles.length : 'черновик OCR Яндекса'}${data.manual_edited ? ' · выверено вручную' : ''}</span>
  `;
  const navEdit = document.getElementById('nav-edit');
  if (navEdit) navEdit.href = `${base}admin.html#${encodeURIComponent(data.scan_id || scanId)}`;

  if (data.prev_id) {
    const a = document.getElementById('nav-prev');
    a.href = isStatic ? `${encodeURIComponent(data.prev_id.slice(0, 8))}.html` : `sheet.html?id=${encodeURIComponent(data.prev_id)}`;
    a.style.display = '';
  }
  if (data.next_id) {
    const a = document.getElementById('nav-next');
    a.href = isStatic ? `${encodeURIComponent(data.next_id.slice(0, 8))}.html` : `sheet.html?id=${encodeURIComponent(data.next_id)}`;
    a.style.display = '';
  }

  const ext = document.getElementById('ext-links');
  let extHtml = '';
  if (data.archive_url) extHtml += `<a class="btn-tool" href="${escHtml(data.archive_url)}" target="_blank" rel="noopener">Яндекс Архив ↗</a>`;
  if (data.source_url) extHtml += `<a class="btn-tool" href="${escHtml(data.source_url)}" target="_blank" rel="noopener">НЭБ / Источник ↗</a>`;
  ext.innerHTML = extHtml;

  // Настройка просмотрщика скана
  const viewerBox = document.getElementById('viewer-box');
  const stage = document.getElementById('viewer-stage');
  const wrap = document.getElementById('scan-wrap');
  const img = document.getElementById('scan-img');
  const svg = document.getElementById('scan-svg');
  const zLabel = document.getElementById('z-label');
  const clipsStage = document.getElementById('clips-stage');
  const tabFull = document.getElementById('tab-full');
  const tabClips = document.getElementById('tab-clips');
  const zoomControls = document.getElementById('zoom-controls');

  img.src = data.scan_url;
  document.getElementById('z-orig').href = data.scan_url;

  let zoom = 100;
  function setZoom(pct, cxFrac, cyFrac) {
    zoom = Math.max(60, Math.min(450, Math.round(pct)));
    wrap.style.width = zoom + '%';
    zLabel.textContent = zoom + '%';
    if (cxFrac !== undefined && cyFrac !== undefined) {
      requestAnimationFrame(() => {
        const sw = wrap.scrollWidth;
        const sh = wrap.scrollHeight;
        stage.scrollLeft = Math.max(0, sw * cxFrac - stage.clientWidth * 0.5);
        stage.scrollTop = Math.max(0, sh * cyFrac - stage.clientHeight * 0.45);
      });
    }
  }

  document.getElementById('z-in').onclick = () => setZoom(zoom + 35);
  document.getElementById('z-out').onclick = () => setZoom(zoom - 35);
  document.getElementById('z-fit').onclick = () => { setZoom(100); stage.scrollTo(0, 0); };
  document.getElementById('z-zones').onclick = () => viewerBox.classList.toggle('zones-hidden');

  // Колесо мыши (с Ctrl) и перетаскивание мышкой
  stage.addEventListener('wheel', e => {
    if (e.ctrlKey) {
      e.preventDefault();
      setZoom(zoom + (e.deltaY < 0 ? 30 : -30));
    }
  }, { passive: false });

  let drag = null;
  stage.addEventListener('mousedown', e => {
    if (e.button !== 0 || e.target.classList.contains('scan-zone')) return;
    drag = { x: e.clientX, y: e.clientY, sl: stage.scrollLeft, st: stage.scrollTop };
    stage.classList.add('dragging');
  });
  window.addEventListener('mousemove', e => {
    if (!drag) return;
    stage.scrollLeft = drag.sl - (e.clientX - drag.x);
    stage.scrollTop = drag.st - (e.clientY - drag.y);
  });
  window.addEventListener('mouseup', () => {
    if (drag) { drag = null; stage.classList.remove('dragging'); }
  });

  function showFullTab() {
    tabFull.classList.add('active');
    tabClips.classList.remove('active');
    stage.style.display = '';
    zoomControls.style.display = 'flex';
    clipsStage.style.display = 'none';
  }
  function showClipsTab() {
    tabClips.classList.add('active');
    tabFull.classList.remove('active');
    stage.style.display = 'none';
    zoomControls.style.display = 'none';
    clipsStage.style.display = 'flex';
  }
  tabFull.onclick = showFullTab;
  tabClips.onclick = showClipsTab;

  function locateBbox(bboxNorm, activeKey) {
    showFullTab();
    document.querySelectorAll('.scan-zone.active').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.article-item.active').forEach(el => el.classList.remove('active'));
    if (activeKey) {
      document.querySelectorAll(`[data-zkey="${activeKey}"]`).forEach(el => el.classList.add('active'));
      const card = document.getElementById('card-' + activeKey);
      if (card) card.classList.add('active');
    }
    if (!bboxNorm || bboxNorm.length !== 4) return;
    const [x1, y1, x2, y2] = bboxNorm;
    const bw = Math.max(40, x2 - x1);
    const targetZoom = Math.max(135, Math.min(340, Math.round(78000 / bw)));
    setZoom(targetZoom, (x1 + x2) / 2000, (y1 + y2) / 2000);
  }

  function formatInlineBold(escaped) {
    return escaped
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/&lt;(b|strong)&gt;(.*?)&lt;\/\1&gt;/gi, '<strong>$2</strong>');
  }

  function formatArticleBody(raw) {
    if (!raw) return '';
    // Сохраняем безопасные HTML-таблицы, остальное экранируем по абзацам
    const parts = raw.split(/(<table[\s\S]*?<\/table>)/gi);
    return parts.map(part => {
      if (/^<table/i.test(part)) {
        const clean = part.replace(/\son\w+="[^"]*"/gi, '').replace(/<script[\s\S]*?<\/script>/gi, '');
        return `<div class="article-table-wrap">${clean.replace(/^<table/i, '<table class="article-table"')}</div>`;
      }
      return part.split(/\n{2,}/).map(p => p.trim()).filter(Boolean)
        .map(p => `<p>${formatInlineBold(escHtml(p)).replace(/\n/g, '<br>')}</p>`).join('');
    }).join('');
  }

  function highlightOparin(txt) {
    return escHtml(txt || '').replace(/(опарин[а-яё]*)/gi, '<mark>$1</mark>');
  }

  // Рисуем SVG-зоны и правую панель
  const textBox = document.getElementById('text-box');
  let svgHtml = '';
  let rightHtml = '';

  if (data.articles && data.articles.length) {
    tabClips.style.display = '';
    tabClips.textContent = `Вырезки (${data.articles.length})`;

    let clipsHtml = '';
    data.articles.forEach(a => {
      const zkey = 'a' + a.idx;
      const [kLabel, kCls] = KIND_META[a.kind] || KIND_META.note;
      if (Array.isArray(a.boxes) && a.boxes.length) {
        a.boxes.forEach(b => {
          if (b && Array.isArray(b.poly) && b.poly.length >= 3) {
            const pts = b.poly.map(p => `${p[0]},${p[1]}`).join(' ');
            svgHtml += `<polygon class="scan-zone" data-zkey="${zkey}" points="${pts}"></polygon>`;
          } else if (Array.isArray(b) && b.length === 4) {
            const [y1, x1, y2, x2] = b;
            svgHtml += `<rect class="scan-zone" data-zkey="${zkey}" x="${x1}" y="${y1}" width="${Math.max(1, x2 - x1)}" height="${Math.max(1, y2 - y1)}" rx="3"></rect>`;
          }
        });
      } else if (a.bbox_norm && a.bbox_norm.length === 4) {
        const [x1, y1, x2, y2] = a.bbox_norm;
        svgHtml += `<rect class="scan-zone" data-zkey="${zkey}" x="${x1}" y="${y1}" width="${x2 - x1}" height="${y2 - y1}" rx="3"></rect>`;
      }
      if (a.clip) {
        clipsHtml += `<div class="clip-card-view">
          <div class="cap"><span><b>${escHtml(a.headline || 'Заметка #' + a.idx)}</b> (${kLabel})</span><a href="${escHtml(a.clip)}" target="_blank">Открыть ↗</a></div>
          <img src="${escHtml(a.clip)}" alt="">
        </div>`;
      }
      const rubric = a.rubric ? `<div class="card-rubric">${escHtml(a.rubric)}</div>` : '';
      const author = a.author ? `<div class="article-author">— ${escHtml(a.author)}</div>` : '';
      const tags = (a.topics || []).map(t => `<span class="tag-chip">#${escHtml(t)}</span>`).join('');
      rightHtml += `<article class="article-item" id="card-${zkey}">
        <div class="article-head-row">
          <span class="kind-badge ${kCls}">${kLabel}</span>
          <button class="btn-tool" data-locate="${zkey}" style="margin-left:auto">Найти на скане</button>
        </div>
        ${rubric}
        <h2>${escHtml(a.headline || '(без заголовка)')}</h2>
        ${formatArticleBody(a.text)}
        ${author}
        ${tags ? `<div class="card-tags" style="margin-top:8px">${tags}</div>` : ''}
      </article>`;
    });
    clipsStage.innerHTML = clipsHtml;
  } else {
    rightHtml += `<div class="notice-banner">
      Эта полоса ещё не прошла выделение целых заметок (<code>extract_articles.py</code>).
      Ниже показаны фрагменты с упоминанием «Опарино» из OCR Яндекса — нажмите <b>«Найти на скане»</b>, чтобы приблизить нужное место на полной полосе.
    </div>`;
    if (data.anchors && data.anchors.length) {
      data.anchors.forEach((an, i) => {
        const zkey = 'y' + i;
        const [x1, y1, x2, y2] = an.bbox_norm;
        svgHtml += `<rect class="scan-zone zone-anchor" data-zkey="${zkey}" x="${x1}" y="${y1}" width="${x2 - x1}" height="${y2 - y1}" rx="3"></rect>`;
        rightHtml += `<article class="article-item" id="card-${zkey}">
          <div class="article-head-row">
            <span class="kind-badge kind-draft">Фрагмент Яндекса #${i + 1}</span>
            <button class="btn-tool" data-locate="${zkey}" style="margin-left:auto">Найти на скане</button>
          </div>
          <p>${highlightOparin(an.text)}</p>
        </article>`;
      });
    } else if (data.snippets && data.snippets.length) {
      rightHtml += `<div class="article-item"><p>${highlightOparin(data.snippets.join(' || '))}</p></div>`;
    }
  }

  // Полный сырой OCR Яндекса (свёрнутый)
  rightHtml += `<details class="raw-ocr">
    <summary>Исходный OCR Яндекса (вся полоса целиком)</summary>
    <div class="raw-ocr-body">${highlightOparin(data.raw_ocr || '(текст отсутствует)')}</div>
  </details>`;

  svg.innerHTML = svgHtml;
  textBox.innerHTML = rightHtml;

  // Привязываем клики на «Найти на скане» и на SVG-рамки
  const bboxByKey = {};
  (data.articles || []).forEach(a => { bboxByKey['a' + a.idx] = a.bbox_norm; });
  (data.anchors || []).forEach((an, i) => { bboxByKey['y' + i] = an.bbox_norm; });

  document.querySelectorAll('[data-locate]').forEach(btn => {
    btn.onclick = () => locateBbox(bboxByKey[btn.dataset.locate], btn.dataset.locate);
  });
  svg.querySelectorAll('.scan-zone').forEach(z => {
    z.onclick = () => {
      const k = z.dataset.zkey;
      locateBbox(bboxByKey[k], k);
      const card = document.getElementById('card-' + k);
      if (card) card.scrollIntoView({ behavior: 'smooth', block: 'center' });
    };
  });

  // Автофокус на выбранную заметку или первое попадание после загрузки скана
  const runInitialFocus = () => {
    if (focusArt && bboxByKey['a' + focusArt]) {
      locateBbox(bboxByKey['a' + focusArt], 'a' + focusArt);
    } else if (data.articles && data.articles.length && bboxByKey['a' + data.articles[0].idx]) {
      locateBbox(bboxByKey['a' + data.articles[0].idx], 'a' + data.articles[0].idx);
    } else if (data.anchors && data.anchors.length) {
      locateBbox(bboxByKey['y0'], 'y0');
    }
  };
  img.onload = runInitialFocus;
  if (img.complete && img.naturalWidth > 0) runInitialFocus();
})();
