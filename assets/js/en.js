(function () {
  document.documentElement.classList.add('js');
  document.addEventListener('DOMContentLoaded', function () {
    var button = document.querySelector('.toggle');
    var menu = document.querySelector('.menu');
    button.addEventListener('click', function () {
      button.setAttribute('aria-expanded', String(menu.classList.toggle('open')));
    });
    // Assembled here so the address is not in the HTML for spam crawlers.
    var address = ['leedh', 'kjpat.net'].join('@');
    document.querySelectorAll('[data-mail]').forEach(function (el) {
      var link = document.createElement('a');
      link.href = 'mailto:' + address;
      link.textContent = address;
      el.replaceChildren(link);
    });
  });
})();
