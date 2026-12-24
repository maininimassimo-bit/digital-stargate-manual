document.addEventListener("DOMContentLoaded", function () {
  const tabs = document.querySelector(".md-tabs__inner");
  if (!tabs) return;

  tabs.addEventListener("wheel", function (event) {
    if (Math.abs(event.deltaY) > Math.abs(event.deltaX)) {
      tabs.scrollLeft += event.deltaY;
      event.preventDefault();
    }
  }, { passive: false });

  const active = tabs.querySelector(".md-tabs__link--active");
  if (active) {
    active.scrollIntoView({ behavior: "instant", block: "nearest", inline: "center" });
  }
});

// On small screens Material overlays one navigation level at a time.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelector('.md-search[role="dialog"]:not([aria-label]):not([aria-labelledby])')
    ?.setAttribute("aria-label", "Ricerca nel portale");
  const drawer = document.getElementById("__drawer");
  const opener = document.querySelector('.md-header__button[for="__drawer"]');
  const root = document.querySelector(".md-sidebar--primary .md-nav--primary");
  const title = root?.querySelector(':scope > label[for="__drawer"]');
  if (!drawer || !opener || !title) return;
  const mobile = matchMedia("(max-width: 76.234375em)");
  // Keep Material labels and their native pointer behavior. Labels cannot take role=button.
  const buttons = new Map();
  function button(label, content, name) {
    if (!content) return;
    const control = document.createElement("span");
    control.tabIndex = 0;
    control.setAttribute("role", "button");
    if (name) control.setAttribute("aria-label", name);
    buttons.set(label, {control, content, tab:label.getAttribute("tabindex")});
  }
  const caption = label => [...label.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
  button(opener, opener.querySelector("svg"), "Menu di navigazione");
  button(title, caption(title), title.textContent.trim() + " - Chiudi menu di navigazione");
  const control = label => buttons.get(label)?.control;
  if (!control(opener) || !control(title)) return;
  const toggles = [...root.querySelectorAll("input.md-nav__toggle")].filter(
    input => input.nextElementSibling?.matches("label.md-nav__link") &&
      input.parentElement.querySelector(":scope > nav.md-nav")
  );
  for (const input of toggles) {
    const label = input.nextElementSibling;
    const up = input.parentElement.querySelector(":scope > nav.md-nav > label.md-nav__title");
    if (!up || !caption(up)) continue;
    button(label, label.querySelector(".md-ellipsis"));
    button(up, caption(up), up.textContent.trim() + " - Indietro");
  }
  function current() {
    let level = root;
    while (true) {
      const next = level.querySelector(":scope > ul > li > .md-nav__toggle:checked ~ nav.md-nav");
      if (!next) return level;
      level = next;
    }
  }
  const back = level => control(level.querySelector(":scope > label.md-nav__title"));
  function sync() {
    if (!mobile.matches) return;
    control(opener).setAttribute("aria-expanded", String(drawer.checked));
    for (const input of toggles) {
      control(input.nextElementSibling)?.setAttribute("aria-expanded", String(input.checked));
    }
  }
  // The mobile trigger and back buttons disappear at the desktop breakpoint.
  // Some engines blur a hidden control before the media query event.
  const inMenu = el => opener.contains(el) || root.contains(el);
  const homeLinks = ".md-header a.md-logo, .md-header a.dsg-enterprise-nav__brand";
  function focusHome() {
    const home = [...document.querySelectorAll(homeLinks)].find(el =>
      el.getClientRects().length && getComputedStyle(el).visibility === "visible");
    home?.focus({preventScroll:true});
  }
  document.addEventListener("blur", event => {
    const source = event.target;
    if (event.relatedTarget || !source.isConnected ||
        (!source.matches?.(homeLinks) && (mobile.matches || !inMenu(source))) ||
        (source.getClientRects().length && getComputedStyle(source).visibility === "visible")) return;
    queueMicrotask(() => {
      if (document.activeElement === document.body) focusHome();
    });
  }, true);
  function configure() {
    const active = document.activeElement;
    const restore = !mobile.matches && inMenu(active);
    if (!mobile.matches && drawer.checked) opener.click();
    for (const [label, {control:button, content, tab}] of buttons) {
      if (mobile.matches && !button.parentNode) {
        label.removeAttribute("tabindex");
        content.replaceWith(button);
        button.append(content);
      } else if (!mobile.matches && button.parentNode) {
        button.replaceWith(content);
        if (tab !== null) label.setAttribute("tabindex", tab);
      }
    }
    if (restore && (!active.isConnected || !active.getClientRects().length ||
        getComputedStyle(active).visibility !== "visible")) focusHome();
    sync();
  }
  configure();
  mobile.addEventListener("change", configure);
  // Native labels, pointer clicks and keyboard activation share the same state change.
  drawer.addEventListener("change", () => {
    sync();
    if (!mobile.matches || document.querySelector("dialog[open], #__search:checked")) return;
    if (drawer.checked) back(current())?.focus({preventScroll:true});
    else if (document.activeElement === document.body || inMenu(document.activeElement)) {
      control(opener).focus({preventScroll:true});
    }
  });
  root.addEventListener("change", event => {
    sync();
    const input = event.target;
    if (!mobile.matches || !drawer.checked || !toggles.includes(input)) return;
    if (input.checked) {
      back(current())?.focus({preventScroll:true});
    } else {
      const previous = control(input.nextElementSibling);
      previous?.focus({preventScroll:true});
      // Reveal the returning branch inside the drawer without moving the document.
      if (previous) {
        const list = previous.closest(".md-nav__list");
        if (list) {
          const item = previous.getBoundingClientRect();
          const clip = list.getBoundingClientRect();
          if (item.top < clip.top + 4 || item.bottom > clip.bottom - 4) {
            list.scrollTop += (item.top + item.bottom - clip.top - clip.bottom) / 2;
          }
        }
      }
    }
  });
  document.addEventListener("keydown", event => {
    if (!mobile.matches || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey ||
        document.querySelector("dialog[open], #__search:checked")) return;
    const target = event.target;
    const activate = event.key === "Enter" || event.key === " ";
    const stop = () => { event.preventDefault(); event.stopPropagation(); };
    if (target === control(opener) && activate) {
      stop();
      if (event.repeat) return;
      opener.click();
      return;
    }
    if (!drawer.checked) return;
    const level = current();
    const up = back(level);
    if (!up) return;
    if (event.key === "Escape" || (target === up && activate)) {
      stop();
      if (event.repeat) return;
      up.parentElement.click();
    } else if (activate && target.parentElement?.matches("label.md-nav__link") && root.contains(target)) {
      stop();
      if (event.repeat) return;
      target.parentElement.click();
    } else if (event.key === "Tab") {
      stop();
      const links = [...level.querySelectorAll(":scope > ul > li > a[href], :scope > ul > li > label.md-nav__link > [role=button]")];
      const items = [up, ...links.filter(el => el.getClientRects().length && getComputedStyle(el).visibility === "visible")];
      const index = items.indexOf(target);
      items[index < 0 ? 0 : (index + (event.shiftKey ? -1 : 1) + items.length) % items.length].focus();
    }
  }, true);
});
