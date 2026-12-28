(function () {
  var key = "holla-theme";
  var stored = null;
  try { stored = localStorage.getItem(key); } catch (e) { /* Storage may be disabled. */ }
  if (stored === "light" || stored === "dark") document.documentElement.setAttribute("data-theme", stored);

  function label() {
    var dark = document.documentElement.getAttribute("data-theme") === "dark" ||
      (!document.documentElement.hasAttribute("data-theme") && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
      button.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
      button.setAttribute("title", dark ? "Switch to light theme" : "Switch to dark theme");
      button.innerHTML = dark ? '<i class="fa fa-sun-o" aria-hidden="true"></i>' : '<i class="fa fa-moon-o" aria-hidden="true"></i>';
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    if (!document.querySelector("[data-theme-toggle]")) {
      var toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "theme-switch auth-theme-toggle";
      toggle.setAttribute("data-theme-toggle", "");
      document.body.appendChild(toggle);
    }
    label();
    document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
      button.addEventListener("click", function () {
        var current = document.documentElement.getAttribute("data-theme");
        var effectiveDark = current === "dark" || (!current && window.matchMedia("(prefers-color-scheme: dark)").matches);
        var next = effectiveDark ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        try { localStorage.setItem(key, next); } catch (e) { /* Theme remains active for this page. */ }
        label();
      });
    });
  });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
    if (!document.documentElement.hasAttribute("data-theme")) label();
  });
}());
