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
