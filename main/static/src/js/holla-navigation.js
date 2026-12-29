(() => {
  const form = document.getElementById('pigaSimu');
  const input = document.getElementById('phoneNumber');
  const openButton = document.getElementById('toggle_mobile_search');
  const closeButton = document.getElementById('close_mobile_search');
  const error = document.getElementById('phoneNumberError');
  const mobileQuery = window.matchMedia('(max-width: 1023px)');

  if (!form || !input || !openButton || !closeButton) return;

  const setSearchOpen = (isOpen, focusInput = false) => {
    const shouldOpen = mobileQuery.matches && isOpen;
    form.hidden = !shouldOpen;
    form.classList.toggle('is-open', shouldOpen);
    openButton.setAttribute('aria-expanded', String(shouldOpen));
    openButton.setAttribute('aria-label', shouldOpen ? 'Close call dial' : 'Open call dial');
    if (shouldOpen && focusInput) input.focus();
  };

  openButton.addEventListener('click', () => {
    setSearchOpen(form.hidden, true);
  });

  closeButton.addEventListener('click', () => {
    setSearchOpen(false);
    openButton.focus();
  });

  input.addEventListener('input', () => {
    if (input.value.trim()) {
      input.removeAttribute('aria-invalid');
      error.hidden = true;
    }
  });

  form.addEventListener('submit', () => {
    if (!input.value.trim()) {
      input.setAttribute('aria-invalid', 'true');
      error.hidden = false;
    } else {
      input.removeAttribute('aria-invalid');
      error.hidden = true;
    }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && mobileQuery.matches && !form.hidden) {
      setSearchOpen(false);
      openButton.focus();
    }
  });

  document.addEventListener('pointerdown', (event) => {
    if (mobileQuery.matches && !form.hidden && !form.contains(event.target) && !openButton.contains(event.target)) {
      setSearchOpen(false);
    }
  });

  const syncBreakpoint = () => {
    if (!mobileQuery.matches) {
      form.hidden = false;
      form.classList.remove('is-open');
      openButton.setAttribute('aria-expanded', 'false');
      openButton.setAttribute('aria-label', 'Open call dial');
    } else {
      setSearchOpen(false);
    }
  };

  mobileQuery.addEventListener('change', syncBreakpoint);
  syncBreakpoint();

  const sidebar = document.getElementById('holla-sidebar');
  sidebar?.querySelectorAll('.side-nav > li > a.active[data-toggle="collapse"]').forEach((toggle) => {
    const selector = toggle.getAttribute('data-target');
    const panel = selector && document.querySelector(selector);
    if (!panel) return;
    panel.classList.add('in');
    toggle.setAttribute('aria-expanded', 'true');
  });

  const accountToggle = document.getElementById('toggle_mobile_nav');
  const accountMenu = document.getElementById('mobile_only_nav');
  const wrapper = document.querySelector('.wrapper');
  const setAccountMenu = (open) => {
    if (!accountToggle || !wrapper || !mobileQuery.matches) return;
    wrapper.classList.toggle('mobile-nav-open', open);
    accountToggle.setAttribute('aria-expanded', String(open));
    accountToggle.setAttribute('aria-label', open ? 'Close account actions' : 'Open account actions');
  };

  accountToggle?.addEventListener('click', () => {
    window.requestAnimationFrame(() => setAccountMenu(wrapper?.classList.contains('mobile-nav-open')));
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && wrapper?.classList.contains('mobile-nav-open')) {
      setAccountMenu(false);
      accountToggle?.focus();
    }
  });
  document.addEventListener('pointerdown', (event) => {
    if (mobileQuery.matches && wrapper?.classList.contains('mobile-nav-open') && !accountMenu?.contains(event.target) && !accountToggle?.contains(event.target)) {
      setAccountMenu(false);
    }
  });
  mobileQuery.addEventListener('change', () => setAccountMenu(false));
})();
