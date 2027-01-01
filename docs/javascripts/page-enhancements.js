(() => {
  'use strict';

  // Some engines scroll only a fragment of the next control into view.
  // Leave pointer focus, programmatic focus and modal scrolling alone.
  document.addEventListener('keydown', event => {
    if (event.key !== 'Tab' || event.altKey || event.ctrlKey || event.metaKey) return;
    const previous = document.activeElement;
    requestAnimationFrame(() => {
      const el = document.activeElement;
      if (event.defaultPrevented || el === previous || !el?.closest('.md-content') ||
          el.closest('dialog, [role="dialog"]') || !el.matches(':focus-visible')) return;
      const rect = el.getBoundingClientRect();
      let top = Math.max(0, document.querySelector('.md-header')?.getBoundingClientRect().bottom || 0);
      const back = document.querySelector('.md-top:not([hidden])')?.getBoundingClientRect();
      if (back && rect.right > back.left && rect.left < back.right) top = Math.max(top, back.bottom);
      const available = innerHeight - top;
      if (!rect.height || rect.height + 16 > available) return;
      if (rect.top < top + 4 || rect.bottom > innerHeight - 4) {
        window.scrollBy({top:rect.top - top - (available - rect.height) / 2, behavior:'instant'});
      }
    });
  });

  const rootUrl = () => {
    const logo = document.querySelector('.md-header__button.md-logo');
    return logo ? new URL(logo.href, document.baseURI) : new URL('./', document.baseURI);
  };

  const href = (path = '') => new URL(path, rootUrl()).href;
  const normalize = (value) => new URL(value, document.baseURI).pathname
    .replace(/index\.html$/, '')
    .replace(/\/+$/, '');

  const ensureNavigationStyles = () => {
    if (document.querySelector('link[data-dsg-enterprise-navigation]')) return;
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = href('styles/enterprise-navigation.css?v=nav-links-20270101');
    link.dataset.dsgEnterpriseNavigation = 'true';
    // A native tab may already have focus before the script or CSS arrives.
    // Keep its exact destination until the user leaves the header.
    const header = document.querySelector('.md-header');
    if (header) {
      // Include native links in WebKit keyboard traversal during the handoff.
      header.querySelectorAll('.md-tabs__link[href]:not([tabindex])').forEach(tab => { tab.tabIndex = 0; });
      const holdTabs = () => {
        if (!header.querySelector('.md-tabs:focus-within')) return;
        header.removeEventListener('focusin', holdTabs);
        link.media = 'not all';
        const resume = event => queueMicrotask(() => {
          // Native Tab can run microtasks before the next focusin event.
          if (header.contains(event.relatedTarget) || header.contains(document.activeElement)) return;
          header.removeEventListener('focusout', resume);
          link.media = 'all';
        });
        header.addEventListener('focusout', resume);
      };
      header.addEventListener('focusin', holdTabs);
      holdTabs();
      const stop = () => header.removeEventListener('focusin', holdTabs);
      link.addEventListener('load', stop, {once: true});
      link.addEventListener('error', stop, {once: true});
    }
    link.addEventListener('load', syncSearchLayout, {once: true});
    document.head.appendChild(link);
  };

  let searchReturnFocus = null;

  const searchToggle = () => document.querySelector('#__search');

  // Material handles character shortcuts at window level. Keep native input and
  // component handlers intact, including search editing and browser shortcuts.
  const characterKeys = new Set(['f', 's', '/', 'p', ',', 'n', '.']);
  const shortcutPreference = 'dsg.characterShortcuts.v1';
  let shortcutsEnabled = true;
  let pageOnly = false;
  const syncShortcuts = () => {
    if (pageOnly) return;
    try { shortcutsEnabled = localStorage.getItem(shortcutPreference) !== 'off'; }
    catch { return; }
    const control = document.querySelector('[data-dsg-shortcuts]');
    if (control && !control.disabled && control.checked !== shortcutsEnabled) {
      control.checked = shortcutsEnabled;
      control.closest('.dsg-shortcuts').querySelector('[role=status]').textContent =
        shortcutsEnabled ? 'Scorciatoie attivate nel browser.' : 'Scorciatoie disattivate nel browser.';
    }
  };
  syncShortcuts();
  window.addEventListener('pageshow', syncShortcuts);
  window.addEventListener('storage', event => {
    if (event.key === shortcutPreference || event.key === null) syncShortcuts();
  });

  document.addEventListener('keydown', event => {
    if (!characterKeys.has(event.key) || event.ctrlKey || event.metaKey || searchToggle()?.checked) return;
    if (!shortcutsEnabled || event.isComposing || event.target.closest?.('dialog[open]')) {
      event.stopPropagation();
    }
  });

  const addShortcutPreference = () => {
    const section = document.querySelector('.md-footer .dsg-shortcuts');
    const control = section?.querySelector('[data-dsg-shortcuts]');
    if (!control || control.dataset.dsgBound) return;
    control.dataset.dsgBound = 'true';
    const status = section.querySelector('[role=status]');
    control.checked = shortcutsEnabled;
    control.addEventListener('change', () => {
      shortcutsEnabled = control.checked;
      try {
        localStorage.setItem(shortcutPreference, shortcutsEnabled ? 'on' : 'off');
        pageOnly = false;
        status.textContent = 'Preferenza salvata in questo browser.';
      } catch {
        pageOnly = true;
        status.textContent = 'Preferenza valida solo per questa pagina.';
      }
    });
    control.disabled = false;
  };

  // Material leaves the initial label in place while the search index is pending.
  // Offer a local alternative without assuming a network failure or retrying.
  let waitTimer, updateMenuMatches;
  let waitObserver;
  const syncSearchWait = open => {
    clearTimeout(waitTimer);
    updateMenuMatches = null;
    waitObserver?.disconnect();
    const meta = document.querySelector('.md-search-result__meta');
    const pending = () => meta?.textContent.trim() === 'Inizializza la ricerca';
    document.querySelector('[data-dsg-search-wait]')?.remove();
    if (!open || !pending()) return;
    waitTimer = setTimeout(() => {
      if (!searchToggle()?.checked || !meta.isConnected || !pending()) return;
      const notice = document.createElement('div');
      notice.dataset.dsgSearchWait = '';
      notice.style.cssText = 'padding:.6rem .8rem;font-size:.8rem;line-height:1.5;color:var(--md-default-fg-color);background:var(--md-default-bg-color)';
      const message = document.createElement('div');
      message.setAttribute('role', 'status');
      const map = document.createElement('a');
      map.href = href('portal-map/');
      map.tabIndex = 0;
      map.style.cssText = 'color:inherit;text-decoration:underline';
      map.textContent = 'Apri la mappa del portale';
      const field = document.querySelector('.md-search__input');
      const matches = document.createElement('div');
      matches.dataset.dsgMenuMatches = '';
      notice.append(message, map, matches);
      meta.after(notice);
      const normalize = value => value.normalize('NFD').replace(/\p{M}/gu,'')
        .toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
      const titles = new Map();
      for (const link of document.querySelectorAll('.md-nav--primary a.md-nav__link[href]')) {
        const url = new URL(link.href);
        if (url.origin !== location.origin || url.hash || url.pathname === location.pathname ||
            !/^https?:$/.test(url.protocol) || titles.has(url.href)) continue;
        const title = link.textContent.trim().replace(/\s+/g,' ');
        if (title) titles.set(url.href, {title, key:normalize(title)});
      }
      const update = () => {
        if (!notice.isConnected || !pending()) return;
        matches.replaceChildren();
        const query = normalize(field.value);
        if (query.length >= 3 && query.length <= 100) {
          const words = query.split(' ');
          const hits = [...titles].filter(([,item])=>words.every(word=>item.key.includes(word)));
          hits.sort(([,a],[,b])=>Number(b.key===query)-Number(a.key===query) ||
            Number(b.key.startsWith(query))-Number(a.key.startsWith(query)) || a.key.length-b.key.length);
          for (const [url,item] of hits.slice(0,3)) {
            const link = document.createElement('a');
            link.href = url;
            link.textContent = item.title;
            link.style.cssText = map.style.cssText + ';display:block;padding:.25rem 0';
            matches.append(link);
          }
        }
        message.textContent = matches.childElementCount
          ? 'Ricerca completa in preparazione. Titoli del menu disponibili: ' + matches.childElementCount + '.'
          : 'La ricerca non \u00e8 ancora pronta. Puoi attendere o consultare la mappa.';
      };
      update();
      notice.addEventListener('keydown', event => {
        if (event.key === 'Shift' || event.key === 'Enter') event.stopPropagation();
        if (event.key !== 'Tab' || event.altKey || event.ctrlKey || event.metaKey) return;
        const links = [field,map,...matches.children];
        const target = links[links.indexOf(event.target) + (event.shiftKey ? -1 : 1)];
        if (!target) return;
        event.preventDefault();
        event.stopPropagation();
        target.focus();
      }, true);
      waitObserver = new MutationObserver(() => {
        if (pending()) return;
        waitObserver.disconnect();
        updateMenuMatches = null;
        if (notice.contains(document.activeElement)) {
          message.textContent = 'La ricerca \u00e8 pronta.';
          notice.addEventListener('focusout', event => {
            if (!notice.contains(event.relatedTarget)) notice.remove();
          });
        } else notice.remove();
      });
      updateMenuMatches = update;
      waitObserver.observe(meta, {childList:true, characterData:true, subtree:true});
    }, 5000);
  };

  const mobileSearch = window.matchMedia('not all and (min-width: 60em)');
  const desktopSearch = window.matchMedia('(min-width: 62.01rem)');
  const syncSearchTabOrder = () => {
    const field = document.querySelector('.md-header__inner .md-search__input');
    const output = document.querySelector('.md-search__output');
    const open = Boolean(searchToggle()?.checked);
    if (output) output.inert = !open;
    if (!field) return;
    if (!open && (mobileSearch.matches || desktopSearch.matches)) {
      field.tabIndex = -1;
    } else field.removeAttribute('tabindex');
  };
  // A breakpoint or the late navigation stylesheet can hide the focused trigger.
  const syncSearchLayout = (event, active = document.activeElement) => {
    syncSearchTabOrder();
    if (searchToggle()?.checked) return;
    const landmark = document.querySelector('.md-header__inner .md-search__inner[role="search"]');
    if (active !== landmark && (!active?.matches('[data-dsg-mobile-search], [data-dsg-search]') ||
        active.getClientRects().length)) return;
    const target = mobileSearch.matches ? document.querySelector('[data-dsg-mobile-search]') :
      desktopSearch.matches ? document.querySelector('[data-dsg-search]') :
      event.type === 'load' ? landmark?.querySelector('.md-search__input') : landmark;
    if (!target?.getClientRects().length || getComputedStyle(target).visibility !== 'visible') return;
    // At tablet widths Material opens the results on input focus. Keep a closed
    // search closed during resize and let the next Tab enter the field.
    if (target === landmark) target.tabIndex = -1;
    target.focus({preventScroll: true});
  };
  // Some engines blur a hidden button before the media query event arrives.
  document.addEventListener('blur', event => {
    const source = event.target;
    if (event.relatedTarget || !source.isConnected) return;
    // The tablet landmark can blur before matchMedia dispatches its change,
    // even while its layout box still exists.
    const leavingTablet = source.matches?.('.md-header__inner .md-search__inner[role="search"]') &&
      (mobileSearch.matches || desktopSearch.matches);
    if (!leavingTablet && (!source.matches?.('[data-dsg-mobile-search], [data-dsg-search]') ||
        source.getClientRects().length)) return;
    queueMicrotask(() => {
      if (document.activeElement === document.body && source.isConnected) syncSearchLayout(event, source);
    });
  }, true);
  desktopSearch.addEventListener('change', syncSearchLayout);
  mobileSearch.addEventListener('change', syncSearchLayout);

  const syncSearchState = () => {
    const toggle = searchToggle();
    const open = Boolean(toggle?.checked);
    document.body.classList.toggle('dsg-search-open', open);
    syncSearchWait(open);
    const mobile = document.querySelector('[data-dsg-mobile-search]');
    const desktop = document.querySelector('[data-dsg-search]');
    const inside = document.activeElement?.closest('.md-search');
    syncSearchTabOrder();
    for (const button of [mobile, desktop]) button?.setAttribute('aria-expanded', String(open));
    if (!open && (searchReturnFocus || inside)) {
      const field = document.querySelector('.md-search__input');
      const target = [searchReturnFocus, mobile, desktop, field].find(el =>
        el instanceof HTMLElement && el !== document.body && el.getClientRects().length &&
        getComputedStyle(el).visibility === 'visible' && (el !== field || field.tabIndex >= 0));
      searchReturnFocus = null;
      if (target && target !== field) target.focus();
    }
  };

  // A partially visible result can keep its heading behind the search field.
  document.addEventListener('focusin', event => {
    const item = event.target;
    if (!(item instanceof HTMLElement) || !item.matches('.md-search-result__link, .md-search-result summary')) return;
    const panel = item.closest('.md-search__scrollwrap');
    if (!panel) return;
    requestAnimationFrame(() => {
      if (document.activeElement !== item || !searchToggle()?.checked) return;
      const bounds = panel.getBoundingClientRect();
      const rect = item.getBoundingClientRect();
      const bottom = Math.min(bounds.bottom, window.innerHeight);
      if (rect.top < bounds.top || rect.height > bottom - bounds.top) {
        panel.scrollTop += rect.top - bounds.top;
      } else if (rect.bottom > bottom) {
        panel.scrollTop += rect.bottom - bottom;
      }
    });
  });

  const ensureSearchBindings = () => {
    const field = document.querySelector('.md-search__input');
    if (field && !field.dataset.dsgInputBound) {
      field.dataset.dsgInputBound = 'true';
      // Material normally closes search on Tab before the index is ready.
      field.addEventListener('keydown', event => {
        if (event.key !== 'Tab' || event.shiftKey || event.altKey || event.ctrlKey || event.metaKey) return;
        const map = document.querySelector('[data-dsg-search-wait] a');
        if (!map || !searchToggle()?.checked) return;
        event.preventDefault();
        event.stopPropagation();
        map.focus();
      }, true);
      // Material listens for keyup and focus. Paste, voice input and mobile
      // keyboards can replace a query without either event. Notify this field
      // only, without invoking global shortcuts or intermediate IME updates.
      const notify = event => {
        if (!event.isComposing) {
          updateMenuMatches?.();
          field.dispatchEvent(new KeyboardEvent('keyup'));
        }
      };
      field.addEventListener('input', notify);
      field.addEventListener('compositionend', notify);
    }
    const toggle = searchToggle();
    if (toggle && !toggle.dataset.dsgSearchBound) {
      toggle.dataset.dsgSearchBound = 'true';
      const label = document.querySelector('.md-header__button[for="__search"]');
      if (label && !document.querySelector('[data-dsg-mobile-search]')) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = label.className;
        button.dataset.dsgMobileSearch = '';
        button.setAttribute('aria-label', field?.getAttribute('aria-label') || 'Cerca');
        button.tabIndex = 0;
        button.append(...Array.from(label.childNodes, node => node.cloneNode(true)));
        button.addEventListener('click', () => {
          searchReturnFocus = button;
          label.click();
          if (toggle.checked) field?.focus();
        });
        label.style.display = 'none';
        label.after(button);
      }
      toggle.addEventListener('change', syncSearchState);
    }

    if (!document.body.dataset.dsgSearchEscapeBound) {
      document.body.dataset.dsgSearchEscapeBound = 'true';
      document.addEventListener('keydown', (event) => {
        const currentToggle = searchToggle();
        if (event.key !== 'Escape' || !currentToggle?.checked) return;
        currentToggle.checked = false;
        currentToggle.dispatchEvent(new Event('change', { bubbles: true }));
      });
    }

    syncSearchState();
  };

  const openSearch = (query = '') => {
    ensureSearchBindings();
    const toggle = searchToggle();
    if (!toggle) return;

    searchReturnFocus = document.activeElement;
    toggle.checked = true;
    toggle.dispatchEvent(new Event('change', { bubbles: true }));

    // A delayed reset can erase the first keystrokes or refocus a closed search.
    const input = document.querySelector('.md-search__input');
    if (!input || !toggle.checked) return;
    input.value = query;
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.focus();
  };

  const drawerGroup = (title, links) => `
    <section class="dsg-docs-drawer__group">
      <strong>${title}</strong>
      ${links.map(([label, path]) => `<a href="${href(path)}"><span>${label}</span><span aria-hidden="true">→</span></a>`).join('')}
    </section>`;

  const drawerMarkup = () => `
    <dialog id="dsg-docs-dialog" class="dsg-docs-drawer" aria-label="Navigazione completa" data-dsg-docs-drawer>
      <div class="dsg-docs-drawer__header">
        <strong>Esplora Digital StarGate</strong>
        <button class="dsg-docs-drawer__close" type="button" data-dsg-docs-close aria-label="Chiudi navigazione">×</button>
      </div>
      <a class="dsg-docs-drawer__search" href="${href('portal-map/')}">Mappa completa del portale →</a>
      <button class="dsg-docs-drawer__search" type="button" data-dsg-drawer-search>Cerca in tutta la documentazione…</button>
      ${drawerGroup('OSSERVATORIO', [
        ['Mission Control', 'mission-control/'],
        ['Stato osservatorio', 'status/'],
        ['Catalogo sessioni', 'scientific-session-catalog/'],
        ['Galleria immagini', 'scientific-image-gallery/'],
        ['Dettaglio sessione', 'scientific-session-detail/'],
        ['Report sessioni', 'session-reports/']
      ])}
      ${drawerGroup('SCIENZA E ANALYTICS', [
        ['Scientific Platform', 'scientific-platform/'],
        ['Observation Planner', 'observation-planner/'],
        ['AI Observatory Assistant', 'bkl042-chat/'],
        ['AI Post-Processing Assistant', 'ai-post-processing-assistant/'],
        ['Scientific Intelligence', 'scientific-platform-intelligence/'],
        ['Analytics Center', 'analytics/'],
        ['Session Comparison', 'session-comparison/'],
        ['Scientific Data Quality', 'scientific-data-quality/'],
        ['Anomaly & Trend', 'anomaly-trend-center/'],
        ['Equipment Performance', 'equipment-performance/']
      ])}
      ${drawerGroup('OPERATIONS E CONOSCENZA', [
        ['Operations Center', 'operations/'],
        ['Architecture Center', 'architecture/'],
        ['Documentation Center', 'documentation/'],
        ['Roadmap', 'roadmap/'],
        ['Governance Center', 'project/'],
        ['Manuale tecnico', 'chapters/01-introduzione/']
      ])}
    </dialog>`;

  const updateActiveLinks = (navigation) => {
    const current = normalize(window.location.href);
    navigation.querySelectorAll('.dsg-enterprise-nav__link').forEach((link) => {
      const path = normalize(link.href);
      const exact = path === current;
      const section = path !== normalize(href()) && current.startsWith(`${path}/`);
      link.classList.toggle('is-active', exact || section);
      if (exact || section) link.setAttribute('aria-current', exact ? 'page' : 'location');
      else link.removeAttribute('aria-current');
    });
    // Match only page destinations, leaving Material's in-page index alone.
    const pages = [
      navigation.querySelector('.dsg-enterprise-nav__brand'),
      ...document.querySelectorAll('[data-dsg-docs-drawer] a[href], .md-nav--primary a.md-nav__link--active[href]')
    ];
    for (const link of pages) {
      if (!link || link.hash) continue;
      if (normalize(link.href) === current) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
  };

  const refreshCurrentPackage = async (navigation) => {
    const label = navigation.querySelector('[data-dsg-current-package]');
    if (!label) return;
    try {
      const read = async () => {
        const response = await fetch(href('data/roadmap.json'), { cache: 'no-store' });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return window.DSG.readProjectionJson(response);
      };
      await window.DSG.readPackage(label, () =>
        window.DSG.initialRoadmap(href('data/roadmap.json'), 'navigation', read));
    } catch {
      // The shared reader publishes fallback only if this request is still current.
      if (!window.DSG?.readPackage) label.textContent = 'Roadmap';
    }
  };

  const buildNavigation = () => {
    ensureNavigationStyles();
    const header = document.querySelector('.md-header');
    if (!header) return;

    let navigation = header.querySelector('.dsg-enterprise-nav');
    if (!navigation) {
      const nativeLogo = document.querySelector('.md-header__button.md-logo');
      if (nativeLogo) nativeLogo.tabIndex = 0;
      const logoSource = nativeLogo?.querySelector('img')?.src || href('assets/images/dsg-brand-mark-web.png');

      navigation = document.createElement('nav');
      navigation.className = 'dsg-enterprise-nav';
      navigation.setAttribute('aria-label', 'Navigazione principale');
      navigation.innerHTML = `
        <a class="dsg-enterprise-nav__brand" aria-label="Digital StarGate Manciano Observatory · Home" tabindex="0" href="${href()}">
          <img src="${logoSource}" alt="" width="44" height="44">
          <div><strong>DIGITAL STARGATE</strong> <small>MANCIANO OBSERVATORY</small></div>
        </a>
        <div class="dsg-enterprise-nav__links">
          <a class="dsg-enterprise-nav__link" tabindex="0" href="${href('mission-control/')}">Osservatorio</a>
          <a class="dsg-enterprise-nav__link" tabindex="0" href="${href('scientific-platform/')}">Scienza</a>
          <a class="dsg-enterprise-nav__link" tabindex="0" href="${href('analytics/')}">Analytics</a>
          <a class="dsg-enterprise-nav__link" tabindex="0" href="${href('operations/')}">Operations</a>
          <a class="dsg-enterprise-nav__link" tabindex="0" href="${href('architecture/')}">Architettura</a>
          <a class="dsg-enterprise-nav__link" tabindex="0" href="${href('roadmap/')}">Roadmap</a>
        </div>
        <div class="dsg-enterprise-nav__utilities">
          <span class="dsg-enterprise-nav__current" data-dsg-current-package role="group" aria-label="Package corrente">…</span>
          <button class="dsg-enterprise-nav__action" type="button" data-dsg-search aria-label="Cerca" aria-expanded="false"><span>Cerca</span> ⌕</button>
          <button class="dsg-enterprise-nav__action" type="button" data-dsg-theme aria-label="Tema · Cambia tema"><span>Tema</span> ◐</button>
          <button class="dsg-enterprise-nav__action" type="button" data-dsg-docs aria-label="Esplora" aria-haspopup="dialog" aria-controls="dsg-docs-dialog" aria-expanded="false"><span>Esplora</span> ☰</button>
        </div>`;
      header.appendChild(navigation);
      document.body.insertAdjacentHTML('beforeend', drawerMarkup());

      const drawer = document.querySelector('[data-dsg-docs-drawer]');
      const trigger = navigation.querySelector('[data-dsg-docs]');
      let previousOverflow = '';

      const setDrawer = (open) => {
        if (!drawer || !trigger || open === drawer.open) return;
        if (open) {
          previousOverflow = document.body.style.overflow;
          drawer.showModal();
          drawer.scrollTop = 0;
          document.body.style.overflow = 'hidden';
          drawer.querySelector('[data-dsg-docs-close]').focus();
        } else {
          drawer.close();
          document.body.style.overflow = previousOverflow;
          trigger.focus({ preventScroll: true });
        }
        trigger.setAttribute('aria-expanded', String(open));
      };

      trigger?.addEventListener('click', () => setDrawer(true));
      drawer?.querySelector('[data-dsg-docs-close]')?.addEventListener('click', () => setDrawer(false));
      drawer?.addEventListener('cancel', (event) => {
        event.preventDefault();
        setDrawer(false);
      });
      drawer?.addEventListener('focusin', (event) => {
        const heading = drawer.querySelector('.dsg-docs-drawer__header');
        if (!heading || heading.contains(event.target)) return;
        const item = event.target.getBoundingClientRect();
        const top = heading.getBoundingClientRect().bottom + 4;
        const bottom = drawer.getBoundingClientRect().bottom - 4;
        if (item.top < top) drawer.scrollTop -= top - item.top;
        else if (item.bottom > bottom) drawer.scrollTop += item.bottom - bottom;
      });
      drawer?.addEventListener('keydown', (event) => {
        if (event.key !== 'Tab' || event.altKey || event.ctrlKey || event.metaKey) return;
        const controls = Array.from(drawer.querySelectorAll('button:enabled, a[href]'))
          .filter(control => control.getClientRects().length && !control.closest('[inert]'));
        const current = controls.indexOf(event.target);
        if (current < 0) return;
        event.preventDefault();
        const step = event.shiftKey ? -1 : 1;
        controls[(current + step + controls.length) % controls.length].focus();
      });
      drawer?.addEventListener('click', (event) => {
        if (event.target !== drawer) return;
        const rect = drawer.getBoundingClientRect();
        if (event.clientX < rect.left || event.clientX > rect.right ||
            event.clientY < rect.top || event.clientY > rect.bottom) setDrawer(false);
      });
      window.matchMedia('(max-width: 62rem)').addEventListener('change', (event) => {
        syncSearchState();
        if (event.matches && drawer?.open) {
          setDrawer(false);
          header.querySelector('.md-header__button.md-logo')?.focus();
        }
      });
      drawer?.querySelector('[data-dsg-drawer-search]')?.addEventListener('click', () => {
        setDrawer(false);
        openSearch();
      });
      drawer?.addEventListener('click', (event) => {
        if (event.target.closest('a')) setDrawer(false);
      });
      navigation.querySelector('[data-dsg-search]')?.addEventListener('click', () => openSearch());
      refreshCurrentPackage(navigation);
    }

    ensureSearchBindings();
    updateActiveLinks(navigation);
  };

  const addBreadcrumb = () => {
    const content = document.querySelector('.md-content__inner');
    if (!content || content.querySelector('.dsg-breadcrumb')) return;
    const heading = content.querySelector(':scope > h1, :scope > .dsg-immersive-page > h1');
    if (!heading || content.querySelector('.dsg-hero')) return;

    const relativePath = normalize(window.location.href)
      .replace(normalize(href()), '')
      .replace(/^\//, '');
    const segments = relativePath.split('/').filter(Boolean);
    if (!segments.length) return;

    const breadcrumb = document.createElement('nav');
    breadcrumb.className = 'dsg-breadcrumb';
    breadcrumb.setAttribute('aria-label', 'Percorso pagina');
    const label = heading.cloneNode(true);
    label.querySelectorAll('.headerlink').forEach(link => link.remove());
    const home = document.createElement('a');
    home.href = href();
    home.textContent = 'Home';
    const separator = document.createElement('span');
    separator.setAttribute('aria-hidden', 'true');
    separator.textContent = '/';
    const current = document.createElement('span');
    current.setAttribute('aria-current', 'page');
    current.textContent = label.textContent.trim();
    breadcrumb.append(home, separator, current);
    heading.parentNode.insertBefore(breadcrumb, heading);
  };

  const addPageNavigation = () => {
    const content = document.querySelector('.md-content__inner');
    if (!content || content.querySelector('.dsg-page-nav')) return;

    const navLinks = [...document.querySelectorAll('.md-nav--primary a.md-nav__link')]
      .filter((link) => {
        const value = link.getAttribute('href');
        return value && !value.startsWith('#') && link.textContent.trim();
      });
    const current = normalize(window.location.href);
    const index = navLinks.findIndex((link) => normalize(link.href) === current);
    if (index < 0) return;

    const previous = navLinks[index - 1];
    const next = navLinks[index + 1];
    if (!previous && !next) return;

    const pageNav = document.createElement('nav');
    pageNav.className = 'dsg-page-nav';
    pageNav.setAttribute('aria-label', 'Navigazione tra le pagine');

    const card = (link, label, arrow) => {
      const element = document.createElement('a');
      element.href = link.href;
      element.innerHTML = `<span class="dsg-page-nav__label">${arrow === 'left' ? '← ' : ''}${label}${arrow === 'right' ? ' →' : ''}</span><span class="dsg-page-nav__title"></span>`;
      element.querySelector('.dsg-page-nav__title').textContent = link.textContent.trim();
      return element;
    };

    if (previous) pageNav.appendChild(card(previous, 'Pagina precedente', 'left'));
    if (next) pageNav.appendChild(card(next, 'Pagina successiva', 'right'));
    content.appendChild(pageNav);
  };

  let tableObserver;
  // Native Tab scrolling may leave just a few pixels of a report link visible.
  document.addEventListener('focusin', event => {
    const link = event.target.closest?.('table[data-session-index] a[href]');
    const wrap = link?.closest('[data-dsg-table-scroll]');
    if (!wrap || !link.matches(':focus-visible')) return;
    const rect = link.getBoundingClientRect();
    const left = wrap.getBoundingClientRect().left + wrap.clientLeft;
    const right = left + wrap.clientWidth;
    const margin = 6;
    if (rect.left < left + margin) wrap.scrollLeft += rect.left - left - margin;
    else if (rect.right > right - margin) wrap.scrollLeft += rect.right - right + margin;
  });

  const enableTableScrolling = () => {
    tableObserver?.disconnect();
    const updates = new Map();
    if (!document.querySelector('article.md-typeset .md-typeset__scrollwrap')) return;
    let heading = '';
    let number = 0;
    for (const el of document.querySelectorAll('article.md-typeset :is(h1,h2,h3,h4,h5,h6,.md-typeset__scrollwrap)')) {
      if (!el.classList.contains('md-typeset__scrollwrap')) {
        const label = el.cloneNode(true);
        label.querySelectorAll('.headerlink').forEach(link => link.remove());
        heading = label.textContent.trim();
        continue;
      }
      const wrap = el;
      // Material now owns horizontal scrolling. Retire the static tab stop.
      const fallback = wrap.parentElement;
      if (fallback?.hasAttribute('data-static-scroll')) {
        for (const attr of ['data-static-scroll', 'role', 'tabindex', 'aria-label']) fallback.removeAttribute(attr);
      }
      const table = wrap.querySelector(':scope > .md-typeset__table > table');
      if (!table || wrap.closest('.dsg-lte-samples,.dsg-table-wrap')) continue;
      if (!wrap.hasAttribute('data-dsg-table-scroll') &&
          wrap.matches('[tabindex],[role],[aria-label],[aria-labelledby]')) continue;
      number++;
      const subject = table.getAttribute('aria-label') || table.caption?.textContent.trim() || heading;
      const reports = table.hasAttribute('data-session-index');
      const name = reports ? 'Scorrimento orizzontale dei report con le frecce sinistra e destra'
        : 'Tabella ' + number + (subject ? ' · ' + subject : '') + '. Scorri con le frecce sinistra e destra';
      const update = () => {
        if (wrap.clientWidth && wrap.scrollWidth > wrap.clientWidth &&
            ['auto', 'scroll'].includes(getComputedStyle(wrap).overflowX)) {
          wrap.dataset.dsgTableScroll = '';
          wrap.tabIndex = 0;
          wrap.setAttribute('role', reports ? 'region' : 'group');
          wrap.setAttribute('aria-label', name);
        } else if (wrap.hasAttribute('data-dsg-table-scroll')) {
          for (const attr of ['data-dsg-table-scroll', 'tabindex', 'role', 'aria-label']) wrap.removeAttribute(attr);
        }
      };
      updates.set(wrap, update);
      updates.set(table, update);
      update();
    }
    if (updates.size && window.ResizeObserver) {
      tableObserver = new ResizeObserver(entries => {
        for (const update of new Set(entries.map(entry => updates.get(entry.target)))) update();
      });
      for (const target of updates.keys()) tableObserver.observe(target);
    }
  };

  // Keep the sticky header compact and offer the full page title on demand.
  let stopTitle = () => {};
  function enableFullTitle() {
    stopTitle();
    const host = document.querySelector('.md-header__title');
    const label = host?.querySelector('[data-md-component="header-topic"] .md-ellipsis');
    if (!label || !window.ResizeObserver || !window.HTMLDialogElement) return;
    const button = document.createElement('button');
    button.type = 'button';
    button.hidden = true;
    button.className = 'dsg-full-title';
    button.setAttribute('aria-haspopup', 'dialog');
    const dialog = document.createElement('dialog');
    dialog.className = 'dsg-title-dialog';
    dialog.setAttribute('aria-label', 'Titolo completo della pagina');
    const full = document.createElement('p');
    full.id = 'dsg-full-page-title';
    dialog.setAttribute('aria-describedby', full.id);
    const close = document.createElement('button');
    close.type = 'button';
    close.textContent = 'Chiudi';
    close.addEventListener('click', () => dialog.close());
    dialog.append(full, close);
    document.body.append(dialog);
    host.append(button);
    const update = () => {
      const title = label.textContent.trim();
      const clipped = host.classList.contains('md-header__title--active') &&
        getComputedStyle(host).visibility === 'visible' &&
        label.clientWidth > 0 && label.scrollWidth > label.clientWidth + 1;
      button.hidden = !clipped;
      button.setAttribute('aria-label', title + ' — Mostra titolo completo');
      full.textContent = title;
      host.toggleAttribute('data-dsg-title-clipped', clipped);
    };
    button.addEventListener('click', () => dialog.showModal());
    const size = new ResizeObserver(update);
    size.observe(label);
    size.observe(host);
    const changes = new MutationObserver(update);
    changes.observe(host, {attributes:true, attributeFilter:['class']});
    changes.observe(label, {childList:true, characterData:true, subtree:true});
    document.fonts.ready.then(update);
    update();
    stopTitle = () => {
      size.disconnect();
      changes.disconnect();
      dialog.close();
      dialog.remove();
      button.remove();
      host.removeAttribute('data-dsg-title-clipped');
    };
  }

  const initialize = () => {
    enableFullTitle();
    enableTableScrolling();
    buildNavigation();
    addShortcutPreference();
    addBreadcrumb();
    addPageNavigation();
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize, { once: true });
    // Analytics and portal map markup precedes this script. Settle both navigation blocks before
    // Material measures the article. The normal initializer also handles late markup.
    if (document.querySelector('.md-content__inner > :is([data-dsg-page="analytics/index.md"], [data-dsg-page="portal-map/index.md"])')) {
      addBreadcrumb();
      addPageNavigation();
    }
  } else {
    initialize();
  }
  if (window.document$?.subscribe) window.document$.subscribe(initialize);
})();
