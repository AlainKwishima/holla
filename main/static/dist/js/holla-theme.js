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
    document.querySelectorAll(".form-group").forEach(function (group, index) {
      var fields = group.querySelectorAll("input:not([type=hidden]), select, textarea");
      var labels = group.querySelectorAll("label");
      if (fields.length !== 1 || labels.length !== 1) return;
      var field = fields[0];
      var fieldLabel = labels[0];
      if (!field.id) field.id = "holla-field-" + index;
      if (!fieldLabel.htmlFor) fieldLabel.htmlFor = field.id;
    });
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

    var syncDialogState = function (modal, open) {
      if (!modal || !modal.classList.contains("modal")) return;
      modal.setAttribute("aria-hidden", String(!open));
      if (open) modal.setAttribute("aria-modal", "true");
      else modal.removeAttribute("aria-modal");
    };
    document.addEventListener("show.bs.modal", function (event) {
      syncDialogState(event.target, true);
    }, true);
    document.addEventListener("hidden.bs.modal", function (event) {
      syncDialogState(event.target, false);
    }, true);
    if (window.jQuery) {
      window.jQuery(document).on("show.bs.modal", ".modal", function () {
        syncDialogState(this, true);
      });
      window.jQuery(document).on("hidden.bs.modal", ".modal", function () {
        syncDialogState(this, false);
      });
    }

    var sidebar = document.getElementById("holla-sidebar");
    var sidebarToggle = document.getElementById("toggle_nav_btn");
    var sidebarBackdrop = document.querySelector("[data-sidebar-close]");
    var wrapper = document.querySelector(".wrapper");
    if (sidebar && sidebarToggle && wrapper) {
      var mobileSidebar = window.matchMedia("(max-width: 1023px)");
      var syncSidebarToggle = function () {
        var expanded = mobileSidebar.matches ? wrapper.classList.contains("sidebar-open") : !wrapper.classList.contains("slide-nav-toggle");
        sidebarToggle.setAttribute("aria-expanded", String(expanded));
        sidebarToggle.setAttribute("aria-label", mobileSidebar.matches ? (expanded ? "Close navigation" : "Open navigation") : (expanded ? "Collapse sidebar" : "Expand sidebar"));
      };
      var setSidebarOpen = function (open, restoreFocus) {
        wrapper.classList.toggle("sidebar-open", open);
        document.body.classList.toggle("sidebar-drawer-open", open);
        sidebar.style.transform = open ? "translateX(0)" : "";
        sidebar.style.visibility = open ? "visible" : "";
        if (sidebarBackdrop) {
          sidebarBackdrop.style.opacity = open ? "1" : "";
          sidebarBackdrop.style.visibility = open ? "visible" : "";
        }
        syncSidebarToggle();
        if (open) {
          var focusSidebar = function () {
            if (!wrapper.classList.contains("sidebar-open")) return;
            var firstLink = sidebar.querySelector("a[href]");
            (firstLink || sidebar).focus({ preventScroll: true });
          };
          sidebar.addEventListener("transitionend", function onSidebarTransition(event) {
            if (event.propertyName !== "transform" || !wrapper.classList.contains("sidebar-open")) return;
            sidebar.removeEventListener("transitionend", onSidebarTransition);
            focusSidebar();
          });
          window.setTimeout(focusSidebar, 260);
        } else if (restoreFocus) {
          sidebarToggle.focus({ preventScroll: true });
        }
      };
      syncSidebarToggle();
      sidebarToggle.addEventListener("click", function (event) {
        if (!mobileSidebar.matches) {
          window.setTimeout(syncSidebarToggle, 0);
          return;
        }
        event.preventDefault();
        event.stopImmediatePropagation();
        setSidebarOpen(!wrapper.classList.contains("sidebar-open"), false);
      }, true);
      if (sidebarBackdrop) sidebarBackdrop.addEventListener("click", function () { setSidebarOpen(false, true); });
      document.addEventListener("keydown", function (event) {
        if (!wrapper.classList.contains("sidebar-open")) return;
        if (event.key === "Escape") {
          event.preventDefault();
          setSidebarOpen(false, true);
        } else if (event.key === "Tab") {
          var focusable = Array.from(sidebar.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')).filter(function (element) { return element.getClientRects().length > 0; });
          if (!focusable.length) { event.preventDefault(); sidebar.focus(); return; }
          var first = focusable[0], last = focusable[focusable.length - 1];
          if (event.shiftKey && (document.activeElement === first || !sidebar.contains(document.activeElement))) { event.preventDefault(); last.focus(); }
          else if (!event.shiftKey && (document.activeElement === last || !sidebar.contains(document.activeElement))) { event.preventDefault(); first.focus(); }
        }
      });
      mobileSidebar.addEventListener("change", function (event) {
        if (!event.matches) setSidebarOpen(false, false);
        syncSidebarToggle();
      });
      sidebar.addEventListener("click", function (event) {
        var link = event.target.closest("a[href]");
        if (mobileSidebar.matches && link && link.getAttribute("href") !== "#" && !link.hasAttribute("data-toggle") && !link.hasAttribute("aria-controls")) setSidebarOpen(false, false);
      });
    }

    var callDial = document.getElementById("pigaSimu");
    var callDialInput = document.getElementById("phoneNumber");
    var callDialToggle = document.getElementById("toggle_mobile_search");
    var callDialClose = document.getElementById("close_mobile_search");
    if (callDial && callDialInput && callDialToggle && window.jQuery) {
      var dialBreakpoint = window.matchMedia("(max-width: 1023px)");
      window.jQuery(callDial).on("shown.bs.collapse", function () {
        callDialToggle.setAttribute("aria-expanded", "true");
        if (callDialClose) callDialClose.setAttribute("aria-expanded", "true");
        if (dialBreakpoint.matches) callDialInput.focus({ preventScroll: true });
      }).on("hidden.bs.collapse", function () {
        callDialToggle.setAttribute("aria-expanded", "false");
        if (callDialClose) callDialClose.setAttribute("aria-expanded", "false");
        if (dialBreakpoint.matches) callDialToggle.focus({ preventScroll: true });
      });
      document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && dialBreakpoint.matches && callDial.classList.contains("in")) {
          event.preventDefault();
          window.jQuery(callDial).collapse("hide");
        }
      });
    }
  });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
    if (!document.documentElement.hasAttribute("data-theme")) label();
  });
}());
