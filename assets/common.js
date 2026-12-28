(function() {
  const root = document.documentElement;
  const savedTheme = localStorage.getItem('oparino-press-theme');
  if (savedTheme === 'dark' || savedTheme === 'light') root.dataset.theme = savedTheme;
  const savedFont = parseInt(localStorage.getItem('oparino-press-font') || '16', 10);
  if (savedFont >= 13 && savedFont <= 24) root.style.setProperty('--reader-font', savedFont + 'px');

  window.toggleTheme = function() {
    const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    localStorage.setItem('oparino-press-theme', next);
  };
  window.bumpFont = function(delta) {
    const cur = parseInt(getComputedStyle(root).getPropertyValue('--reader-font') || '16', 10);
    const nxt = Math.max(13, Math.min(24, cur + delta));
    root.style.setProperty('--reader-font', nxt + 'px');
    localStorage.setItem('oparino-press-font', String(nxt));
  };
  window.escHtml = function(s) {
    return String(s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  };
  window.KIND_META = {
    article: ['Статья', 'kind-article'],
    note: ['Заметка', 'kind-note'],
    telegram: ['Телеграмма', 'kind-telegram'],
    decree: ['Указ / пост.', 'kind-decree'],
    photo: ['Фото', 'kind-photo'],
    ad: ['Объявление', 'kind-ad'],
    table: ['Сводка / таблица', 'kind-table'],
    list_mention: ['В списке', 'kind-list'],
    draft: ['Черновик OCR', 'kind-draft']
  };
})();
