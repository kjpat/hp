(function () {
  var form = document.querySelector('.search');
  var input = document.getElementById('q');
  var result = document.querySelector('.result');
  var items = document.querySelectorAll('[data-text]');
  form.hidden = false;
  function filter() {
    var words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    var shown = 0;
    items.forEach(function (el) {
      el.hidden = !words.every(function (w) { return el.dataset.text.indexOf(w) !== -1; });
      if (!el.hidden) shown += 1;
    });
    result.textContent = !words.length ? '' : shown ? shown + '건을 찾았습니다.' : '찾는 자료가 없습니다. 다른 단어로 검색해 보세요.';
  }
  form.addEventListener('submit', function (e) { e.preventDefault(); });
  input.addEventListener('input', filter);
})();
