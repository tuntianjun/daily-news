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

/* 每日要闻 · 访问统计（目录模块下方独立板块）与访问明细弹层
   - 数据源：TextDB 公共文本库（单份 JSON 日志：{v:1, visits:[{i:IP, t:秒级时间戳, p:页面, k:记录标识}]}）
   - 每次页面浏览追加一条记录；累计访问次数 = 合法明细条数（同源计算，始终一致）
   - 点击统计板块打开明细弹层，逐条列出 IP 与访问时间（北京时间，精确到秒）
   - 本地预览（file:// / localhost / 127.0.0.1）只读不写入；网络失败回退 localStorage 缓存 */
(function () {
  var toggle = document.querySelector('[data-visit-toggle]');
  var pop = document.getElementById('visit-pop');
  if (!toggle || !pop || !window.fetch) return;

  var storeKey = toggle.getAttribute('data-visit-store') || '';
  var api = (toggle.getAttribute('data-visit-api') || 'https://textdb.online').replace(/\/+$/, '');
  if (!storeKey) return;

  var elCount = document.querySelector('[data-visit-count]');
  var elTotal = pop.querySelector('[data-visit-total]');
  var elRows = pop.querySelector('[data-visit-rows]');
  var elRecordCount = pop.querySelector('[data-visit-record-count]');
  var elStatus = pop.querySelector('[data-visit-status]');
  var elEmpty = pop.querySelector('[data-visit-empty]');
  var elWrap = pop.querySelector('.vp-table-wrap');
  var closeBtn = pop.querySelector('.vp-close');
  var cacheKey = 'myw-visit-log:' + storeKey;

  var host = window.location.hostname || '';
  var isLocal = !/^https?:$/.test(window.location.protocol) ||
    host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '';

  var current = null;   // 最近一次成功读取的日志文档
  var loading = false;

  function fmtInt(n) {
    return String(Math.max(0, Math.floor(n))).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }
  function pad2(n) {
    return n < 10 ? '0' + n : '' + n;
  }
  function fmtTime(sec) {
    // 统一按北京时间（UTC+8）展示，使用 UTC 取值避免受访客本机时区影响
    var d = new Date((Number(sec) + 8 * 3600) * 1000);
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()) + ' ' +
      pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()) + ':' + pad2(d.getUTCSeconds());
  }
  function pageTag() {
    var p = window.location.pathname || '';
    var m = p.match(/issues\/(\d{4}-\d{2}-\d{2})\.html$/);
    if (m) return m[1];
    if (/\/$/.test(p) || /\/index\.html$/.test(p)) return 'index';
    return p.replace(/^.*\//, '') || 'index';
  }
  function pageLabel(p) {
    if (!p || p === 'index') return '首页';
    return /^\d{4}-\d{2}-\d{2}$/.test(p) ? p + ' 期页' : String(p);
  }
  function rid() {
    try {
      var a = new Uint8Array(4);
      (window.crypto || window.msCrypto).getRandomValues(a);
      var s = '';
      for (var i = 0; i < a.length; i++) s += ('0' + a[i].toString(16)).slice(-2);
      return s;
    } catch (e) {
      return Math.floor(Math.random() * 0xffffffff).toString(16);
    }
  }

  function validVisits(doc) {
    var arr = doc && Object.prototype.toString.call(doc.visits) === '[object Array]' ? doc.visits : [];
    var out = [];
    for (var i = 0; i < arr.length; i++) {
      var v = arr[i];
      if (!v || typeof v.t !== 'number' || !isFinite(v.t)) continue;
      if (typeof v.i !== 'string' || !v.i) continue;
      out.push({
        i: v.i.slice(0, 64),
        t: Math.floor(v.t),
        p: typeof v.p === 'string' ? v.p.slice(0, 40) : '',
        k: typeof v.k === 'string' ? v.k.slice(0, 16) : ''
      });
    }
    out.sort(function (a, b) { return b.t - a.t; });
    return out;
  }
  function normDoc(doc) {
    return { v: 1, visits: validVisits(doc) };
  }

  function cacheSave(doc) {
    try {
      window.localStorage.setItem(cacheKey, JSON.stringify({ at: Date.now(), doc: doc }));
    } catch (e) {}
  }
  function cacheLoad() {
    try {
      var raw = window.localStorage.getItem(cacheKey);
      if (!raw) return null;
      var o = JSON.parse(raw);
      return o && o.doc ? normDoc(o.doc) : null;
    } catch (e) { return null; }
  }

  function timedFetch(url, opts, ms) {
    return new Promise(function (resolve, reject) {
      var done = false;
      var ctrl = window.AbortController ? new window.AbortController() : null;
      var timer = setTimeout(function () {
        if (done) return;
        done = true;
        if (ctrl) { try { ctrl.abort(); } catch (e) {} }
        reject(new Error('timeout'));
      }, ms);
      var init = opts || {};
      if (ctrl) init.signal = ctrl.signal;
      window.fetch(url, init).then(function (r) {
        return r.text().then(function (txt) {
          if (done) return;
          done = true;
          clearTimeout(timer);
          if (!r.ok) { reject(new Error('HTTP ' + r.status)); return; }
          resolve(txt);
        });
      }).catch(function (err) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        reject(err);
      });
    });
  }

  function loadLog() {
    return timedFetch(api + '/' + encodeURIComponent(storeKey) + '?_=' + Date.now(), {
      method: 'GET', cache: 'no-store', mode: 'cors', credentials: 'omit'
    }, 10000).then(function (txt) {
      txt = (txt || '').trim();
      if (!txt) return { v: 1, visits: [] };
      var j;
      try { j = JSON.parse(txt); } catch (e) { throw new Error('bad log json'); }
      return normDoc(j);
    });
  }
  function saveLog(doc) {
    return timedFetch(api + '/update/?key=' + encodeURIComponent(storeKey), {
      method: 'POST', cache: 'no-store', mode: 'cors', credentials: 'omit',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' },
      body: 'value=' + encodeURIComponent(JSON.stringify(doc))
    }, 15000).then(function (txt) {
      var j = null;
      try { j = JSON.parse(txt); } catch (e) {}
      if (!j || j.status !== 1) throw new Error('save failed');
      return true;
    });
  }

  function parseIP(text, kind) {
    if (kind === 'ipify' || kind === 'whois' || kind === 'ipinfo') {
      try {
        var j = JSON.parse(text);
        var ip = j && (j.ip || j.ipString);
        return ip ? String(ip).trim() : '';
      } catch (e) { return ''; }
    }
    if (kind === 'ipip') {
      var m = String(text || '').match(/当前\s*IP[：:]\s*([0-9a-fA-F:.]+)/);
      return m ? m[1] : '';
    }
    var t = String(text || '').trim();
    return /^[0-9a-fA-F:.]{3,45}$/.test(t) ? t : '';
  }
  function lookupIP() {
    var sources = [
      ['https://api64.ipify.org?format=json', 'ipify'],
      ['https://ipwho.is/', 'whois'],
      ['https://ipinfo.io/json', 'ipinfo'],
      ['https://myip.ipip.net', 'ipip'],
      ['https://api.ip.sb/ip', 'raw']
    ];
    return new Promise(function (resolve) {
      var pending = sources.length;
      var settled = false;
      var timer = setTimeout(function () {
        if (settled) return;
        settled = true;
        resolve('未知');
      }, 6500);
      function finish(ip) {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(ip);
      }
      sources.forEach(function (src) {
        timedFetch(src[0], { method: 'GET', cache: 'no-store', mode: 'cors', credentials: 'omit' }, 6000)
          .then(function (txt) {
            var ip = parseIP(txt, src[1]);
            if (ip) finish(ip);
          }).catch(function () {}).then(function () {
            pending -= 1;
            if (pending === 0) finish('未知');
          });
      });
    });
  }

  function recordVisit() {
    return lookupIP().then(function (ip) {
      var rec = { i: ip, t: Math.floor(Date.now() / 1000), p: pageTag(), k: rid() };
      function has(doc) {
        for (var i = 0; i < doc.visits.length; i++) {
          if (doc.visits[i].k === rec.k) return true;
        }
        return false;
      }
      function attempt(doc, left) {
        if (has(doc)) return Promise.resolve(doc);
        var list = doc.visits.map(function (v) { return { i: v.i, t: v.t, p: v.p }; });
        list.sort(function (a, b) { return a.t - b.t; });
        list.push(rec);
        var next = { v: 1, visits: list };
        return saveLog(next).then(function () {
          // 写入后回读校验：若并发写入覆盖了本条，则基于最新内容重试追加
          return loadLog().then(function (check) {
            if (has(check)) return check;
            if (left > 1) return attempt(check, left - 1);
            return check;
          }, function () {
            return normDoc(next);
          });
        });
      }
      return loadLog().then(function (doc) {
        return attempt(normDoc(doc), 3);
      });
    });
  }

  function setCount(n) {
    var txt = n === null ? '—' : fmtInt(n);
    if (elCount) elCount.textContent = txt;
    if (elTotal) elTotal.textContent = txt;
  }

  function render(doc, statusText) {
    current = doc;
    var visits = doc ? doc.visits : [];
    setCount(visits.length);
    if (elRecordCount) elRecordCount.textContent = fmtInt(visits.length);
    if (elRows) {
      while (elRows.firstChild) elRows.removeChild(elRows.firstChild);
      for (var i = 0; i < visits.length; i++) {
        var v = visits[i];
        var tr = document.createElement('tr');
        var tdNum = document.createElement('td');
        tdNum.className = 'vp-num';
        tdNum.textContent = String(visits.length - i);
        var tdIp = document.createElement('td');
        tdIp.className = 'vp-ip';
        tdIp.textContent = v.i;
        var tdTime = document.createElement('td');
        tdTime.className = 'vp-time';
        tdTime.textContent = fmtTime(v.t);
        var tdPage = document.createElement('td');
        tdPage.className = 'vp-page';
        tdPage.textContent = pageLabel(v.p);
        tr.appendChild(tdNum);
        tr.appendChild(tdIp);
        tr.appendChild(tdTime);
        tr.appendChild(tdPage);
        elRows.appendChild(tr);
      }
    }
    if (elEmpty) elEmpty.hidden = visits.length > 0;
    if (elWrap) elWrap.hidden = visits.length === 0;
    if (elStatus && statusText !== undefined) elStatus.textContent = statusText || '';
  }

  function openPop() {
    pop.hidden = false;
    toggle.setAttribute('aria-expanded', 'true');
    document.body.classList.add('pop-open');
    if (!current) {
      if (elStatus) elStatus.textContent = '正在读取访问日志…';
      if (elEmpty) elEmpty.hidden = true;
      if (elWrap) elWrap.hidden = true;
    }
    refreshView();
    if (closeBtn) closeBtn.focus();
  }
  function closePop() {
    if (pop.hidden) return;
    pop.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('pop-open');
    toggle.focus();
  }

  /* 只读取最新日志并重绘（不新增访问记录）；用于打开弹层时刷新 */
  function refreshView() {
    if (loading) return;
    loading = true;
    if (elStatus) elStatus.textContent = '正在刷新访问记录…';
    loadLog().then(function (doc) {
      cacheSave(doc);
      render(doc, isLocal ? '本地预览模式：仅展示已有记录，不新增本次访问' : '已读取最新访问记录');
    }).catch(function () {
      if (current) {
        if (elStatus) elStatus.textContent = '刷新失败，当前显示上次读取的结果';
      } else {
        setCount(null);
        if (elStatus) elStatus.textContent = '访问日志暂时无法连接，请稍后再试';
      }
    }).then(function () { loading = false; });
  }

  function init() {
    var cached = cacheLoad();
    if (cached) render(cached, '');

    toggle.addEventListener('click', function (e) {
      if (e && e.preventDefault) e.preventDefault();
      openPop();
    });
    var closers = pop.querySelectorAll('[data-visit-close]');
    for (var i = 0; i < closers.length; i++) {
      closers[i].addEventListener('click', closePop);
    }
    document.addEventListener('keydown', function (e) {
      if (pop.hidden) return;
      if (e.key === 'Escape' || e.key === 'Esc' || e.keyCode === 27) closePop();
    });

    if (isLocal) {
      loadLog().then(function (doc) {
        render(doc, '本地预览模式：仅展示已有记录，不新增本次访问');
      }).catch(function () {
        if (!current) {
          setCount(null);
          if (elStatus) elStatus.textContent = '访问日志暂时无法连接，请稍后再试';
          if (elEmpty) elEmpty.hidden = false;
          if (elWrap) elWrap.hidden = true;
        }
      });
      return;
    }

    loading = true;
    if (elStatus) elStatus.textContent = '正在读取访问日志…';
    recordVisit().then(function (doc) {
      cacheSave(doc);
      render(doc, '已记录本次页面浏览');
    }).catch(function () {
      if (current) {
        if (elStatus) elStatus.textContent = '访问日志暂时无法连接，当前显示上次读取的结果';
      } else {
        setCount(null);
        if (elStatus) elStatus.textContent = '访问日志暂时无法连接，请稍后再试';
        if (elEmpty) elEmpty.hidden = false;
        if (elWrap) elWrap.hidden = true;
      }
    }).then(function () {
      loading = false;
      if (!pop.hidden && !current) refreshView();
    });
  }

  init();
})();
