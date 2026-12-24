/* 每日要闻 · 往期归档页：按月份 / 具体日期 / 关键词筛选并排序（纯前端，无依赖） */
(function () {
  var list = document.getElementById('arch-list');
  if (!list) return;
  var items = Array.prototype.slice.call(list.querySelectorAll('.arch-item'));
  var monthSel = document.getElementById('f-month');
  var dateInp = document.getElementById('f-date');
  var qInp = document.getElementById('f-q');
  var sortSel = document.getElementById('f-sort');
  var resetBtn = document.getElementById('f-reset');
  var resetBtn2 = document.getElementById('f-reset2');
  var result = document.getElementById('arch-result');
  var empty = document.getElementById('arch-empty');
  var total = items.length;

  function norm(s) {
    return (s || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  function apply(pushUrl) {
    var m = monthSel ? monthSel.value : '';
    var d = dateInp ? dateInp.value.trim() : '';
    var rawQ = qInp ? qInp.value.trim() : '';
    var q = norm(rawQ);
    var terms = q ? q.split(' ').filter(Boolean) : [];
    var shown = 0;

    items.forEach(function (it) {
      var ok = (!m || it.getAttribute('data-month') === m) &&
        (!d || it.getAttribute('data-date') === d) &&
        terms.every(function (t) { return (it.getAttribute('data-search') || '').indexOf(t) !== -1; });
      if (ok) {
        it.hidden = false;
        it.removeAttribute('hidden');
        shown++;
      } else {
        it.hidden = true;
        it.setAttribute('hidden', '');
      }
    });

    var asc = !!(sortSel && sortSel.value === 'asc');
    var sorted = items.slice().sort(function (a, b) {
      var ia = parseInt(a.getAttribute('data-index'), 10) || 0;
      var ib = parseInt(b.getAttribute('data-index'), 10) || 0;
      return asc ? ia - ib : ib - ia;
    });
    sorted.forEach(function (it) { list.appendChild(it); });

    if (result) {
      if (m || d || rawQ) {
        var parts = [];
        if (m) parts.push('月份 ' + m);
        if (d) parts.push('日期 ' + d);
        if (rawQ) parts.push('关键词“' + rawQ + '”');
        result.textContent = '筛选结果：' + shown + ' / ' + total + ' 期（' + parts.join('，') + '）';
      } else {
        result.textContent = '共 ' + total + ' 期（' + (asc ? '最早在前' : '最新在前') + '）';
      }
    }
    if (empty) {
      if (shown === 0) {
        empty.hidden = false;
        empty.removeAttribute('hidden');
      } else {
        empty.hidden = true;
        empty.setAttribute('hidden', '');
      }
    }
    if (pushUrl !== false && window.history && history.replaceState) {
      var params = [];
      function add(k, v) {
        if (v) params.push(k + '=' + encodeURIComponent(v));
      }
      add('month', m);
      add('date', d);
      add('q', rawQ);
      add('sort', asc ? 'asc' : '');
      try {
        history.replaceState(null, '', params.length ? '?' + params.join('&') : location.pathname);
      } catch (e) { /* 某些环境（如 file://）可能禁止改写地址，忽略 */ }
    }
  }

  function reset() {
    if (monthSel) monthSel.value = '';
    if (dateInp) dateInp.value = '';
    if (qInp) qInp.value = '';
    if (sortSel) sortSel.value = 'desc';
    apply();
    if (qInp) qInp.focus();
  }

  // 从地址栏参数恢复筛选状态（便于分享筛选结果）
  try {
    var p = new URLSearchParams(location.search);
    var pm = p.get('month');
    var pd = p.get('date');
    var pq = p.get('q');
    var ps = p.get('sort');
    if (pm && monthSel) monthSel.value = pm;
    if (pd && dateInp) dateInp.value = pd;
    if (pq && qInp) qInp.value = pq;
    if (ps === 'asc' && sortSel) sortSel.value = 'asc';
  } catch (e) { /* 忽略 */ }

  if (monthSel) {
    monthSel.addEventListener('change', function () {
      if (monthSel.value && dateInp && dateInp.value && dateInp.value.slice(0, 7) !== monthSel.value) {
        dateInp.value = '';
      }
      apply();
    });
  }
  if (dateInp) {
    dateInp.addEventListener('change', function () {
      // 选定具体日期后，若与月份下拉不一致则放宽月份为全部，避免空结果
      if (dateInp.value && monthSel && monthSel.value && dateInp.value.slice(0, 7) !== monthSel.value) {
        monthSel.value = '';
      }
      apply();
    });
  }
  if (qInp) {
    var timer = null;
    qInp.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () { apply(); }, 120);
    });
  }
  if (sortSel) sortSel.addEventListener('change', function () { apply(); });
  if (resetBtn) resetBtn.addEventListener('click', reset);
  if (resetBtn2) resetBtn2.addEventListener('click', reset);

  apply();
})();
