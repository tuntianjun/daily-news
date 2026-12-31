/* 每日要闻 · 正文页站点导航条：切换日期时跳转到对应日期的独立归档页面 */
(function () {
  var sel = document.getElementById('sbar-date');
  if (!sel) return;
  sel.addEventListener('change', function () {
    var base = sel.getAttribute('data-base') || '';
    var d = sel.value;
    if (d) window.location.href = base + d + '.html';
  });
})();

/* 每日要闻 · 左侧目录末项：累计访问次数（Abacus 计数，每次页面浏览计 1 次）
   计数服务不可达时：先显示 localStorage 缓存值，再退化为只读累计值，最后显示「—」；
   本地预览（file:// / localhost / 127.0.0.1）只读取当前累计值，不递增计数。 */
(function () {
  var el = document.querySelector('[data-visit-count]');
  if (!el || !window.fetch) return;
  var ns = el.getAttribute('data-visit-ns') || 'tuntianjun';
  var key = el.getAttribute('data-visit-key') || 'daily-news';
  var api = 'https://abacus.jasoncameron.dev';
  var cacheKey = 'myw-visits:' + ns + '/' + key;
  var host = window.location.hostname || '';
  var isLocal = !/^https?:$/.test(window.location.protocol) ||
    host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '';

  function fmt(n) {
    return String(Math.max(0, Math.floor(n))).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }
  function show(n, note) {
    el.textContent = fmt(n);
    var row = el.closest ? el.closest('.toc-visit-in') : null;
    if (row) row.setAttribute('title', '本站累计访问次数：' + fmt(n) + ' 次' + (note ? '（' + note + '）' : ''));
  }
  function cached() {
    try {
      var v = window.localStorage.getItem(cacheKey);
      return v === null ? null : parseInt(v, 10);
    } catch (e) { return null; }
  }
  function remember(n) {
    try { window.localStorage.setItem(cacheKey, String(n)); } catch (e) {}
  }
  function get(url, cb) {
    var done = false;
    function finish(ok, data) {
      if (done) return;
      done = true;
      cb(ok, data);
    }
    var ctrl = window.AbortController ? new window.AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); finish(false); }, 8000);
    window.fetch(url, {
      method: 'GET', cache: 'no-store', mode: 'cors', credentials: 'omit',
      signal: ctrl ? ctrl.signal : undefined
    }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function (j) {
      clearTimeout(timer);
      finish(true, j && typeof j.value === 'number' ? j.value : null);
    }).catch(function () {
      clearTimeout(timer);
      finish(false);
    });
  }

  var pre = cached();
  if (pre !== null && !isNaN(pre)) show(pre, '上次记录');

  get(api + (isLocal ? '/get/' : '/hit/') + encodeURIComponent(ns) + '/' + encodeURIComponent(key), function (ok, value) {
    if (ok && value !== null) {
      if (!isLocal) remember(value);
      show(value, isLocal ? '本地预览不计数' : '');
      return;
    }
    if (isLocal) {
      if (pre === null) el.textContent = '—';
      return;
    }
    get(api + '/get/' + encodeURIComponent(ns) + '/' + encodeURIComponent(key), function (ok2, v2) {
      if (ok2 && v2 !== null) {
        remember(v2);
        show(v2, '');
      } else if (pre === null) {
        el.textContent = '—';
      }
    });
  });
})();
