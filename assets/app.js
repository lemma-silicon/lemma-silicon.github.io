/* Lemma Silicon - site behaviour.
   Loaded synchronously in <head> so the theme is applied before first paint.
   No dependencies and no network requests. */
(function () {
  "use strict";

  var THEME_KEY = "lemma-theme";
  var FOUNDER_EMAIL = "founder@lemmasilicon.dev";
  var root = document.documentElement;

  /* ---- Theme, before first paint ------------------------------------- */

  function storedTheme() {
    try {
      var value = window.localStorage.getItem(THEME_KEY);
      return value === "light" || value === "dark" ? value : null;
    } catch (err) {
      return null;
    }
  }

  var lightQuery = window.matchMedia ? window.matchMedia("(prefers-color-scheme: light)") : null;

  function preferredTheme() {
    return storedTheme() || (lightQuery && lightQuery.matches ? "light" : "dark");
  }

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "light" ? "#F7F8FA" : "#0C1017");
    var label = theme === "light" ? "Switch to dark theme" : "Switch to light theme";
    Array.prototype.forEach.call(document.querySelectorAll("[data-theme-toggle]"), function (button) {
      button.setAttribute("aria-label", label);
      button.setAttribute("title", label);
    });
  }

  root.classList.add("js");
  applyTheme(preferredTheme());

  var reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var canReveal = !reducedMotion && "IntersectionObserver" in window;
  if (canReveal) root.classList.add("reveal");

  /* ---- Helpers ------------------------------------------------------- */

  function $(selector, scope) { return (scope || document).querySelector(selector); }
  function $$(selector, scope) { return Array.prototype.slice.call((scope || document).querySelectorAll(selector)); }

  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.className = "visually-hidden";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (err) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(
        function () { return true; },
        function () { return fallbackCopy(text); }
      );
    }
    return Promise.resolve(fallbackCopy(text));
  }

  var copyTimers = new WeakMap();

  function flashCopied(button, ok) {
    var label = $("[data-copy-label]", button) || button;
    if (!button.hasAttribute("data-original")) button.setAttribute("data-original", label.textContent);
    label.textContent = ok ? "Copied!" : "Press Ctrl or Cmd + C";
    button.classList.toggle("is-copied", ok);
    var status = $("#copy-status");
    if (status) status.textContent = ok ? "Copied to clipboard" : "Copy failed. Select the text and copy it manually.";
    window.clearTimeout(copyTimers.get(button));
    copyTimers.set(button, window.setTimeout(function () {
      label.textContent = button.getAttribute("data-original");
      button.classList.remove("is-copied");
      if (status) status.textContent = "";
    }, 2200));
  }

  /* ---- Theme toggle -------------------------------------------------- */

  function initTheme() {
    applyTheme(preferredTheme());
    $$("[data-theme-toggle]").forEach(function (button) {
      button.addEventListener("click", function () {
        var next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
        try { window.localStorage.setItem(THEME_KEY, next); } catch (err) { /* private mode */ }
        applyTheme(next);
      });
    });
    if (lightQuery && lightQuery.addEventListener) {
      lightQuery.addEventListener("change", function () {
        if (!storedTheme()) applyTheme(preferredTheme());
      });
    }
    window.addEventListener("storage", function (event) {
      if (event.key === THEME_KEY) applyTheme(preferredTheme());
    });
  }

  /* ---- Mobile navigation drawer -------------------------------------- */

  function initDrawer() {
    var openButton = $("[data-drawer-open]");
    var drawer = $("#nav-drawer");
    var backdrop = $(".drawer-backdrop");
    if (!openButton || !drawer || !backdrop) return;

    function isOpen() { return drawer.classList.contains("is-open"); }

    function setOpen(open, restoreFocus) {
      drawer.classList.toggle("is-open", open);
      backdrop.classList.toggle("is-open", open);
      document.body.classList.toggle("drawer-open", open);
      openButton.setAttribute("aria-expanded", String(open));
      $$("header, main, footer").forEach(function (el) {
        if (drawer.contains(el)) return;
        if (open) el.setAttribute("inert", "");
        else el.removeAttribute("inert");
      });
      if (open) {
        var first = $("[data-drawer-close]", drawer);
        if (first) first.focus();
      } else if (restoreFocus) {
        openButton.focus();
      }
    }

    openButton.addEventListener("click", function () { setOpen(true); });
    backdrop.addEventListener("click", function () { setOpen(false, true); });
    drawer.addEventListener("click", function (event) {
      if (event.target.closest("[data-drawer-close]")) setOpen(false, true);
      else if (event.target.closest("a")) setOpen(false, false);
    });
    document.addEventListener("keydown", function (event) {
      if (!isOpen()) return;
      if (event.key === "Escape") {
        setOpen(false, true);
        return;
      }
      if (event.key !== "Tab") return;
      var items = $$("a[href], button:not([disabled])", drawer);
      var firstItem = items[0];
      var lastItem = items[items.length - 1];
      if (event.shiftKey && document.activeElement === firstItem) {
        event.preventDefault();
        lastItem.focus();
      } else if (!event.shiftKey && document.activeElement === lastItem) {
        event.preventDefault();
        firstItem.focus();
      }
    });
    if (window.matchMedia) {
      var wide = window.matchMedia("(min-width: 921px)");
      if (wide.addEventListener) {
        wide.addEventListener("change", function () { if (wide.matches && isOpen()) setOpen(false); });
      }
    }
  }

  /* ---- Accessible tabs ----------------------------------------------- */

  function initTabs() {
    $$("[data-tabs]").forEach(function (group) {
      var tabs = $$('[role="tab"]', group);
      var panels = tabs.map(function (tab) { return document.getElementById(tab.getAttribute("aria-controls")); });

      function select(index, focus) {
        tabs.forEach(function (tab, i) {
          var active = i === index;
          tab.setAttribute("aria-selected", String(active));
          tab.tabIndex = active ? 0 : -1;
          panels[i].hidden = !active;
        });
        if (focus) tabs[index].focus();
      }

      tabs.forEach(function (tab, index) {
        tab.addEventListener("click", function () { select(index, false); });
        tab.addEventListener("keydown", function (event) {
          var next = null;
          if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
          else if (event.key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
          else if (event.key === "Home") next = 0;
          else if (event.key === "End") next = tabs.length - 1;
          if (next === null) return;
          event.preventDefault();
          select(next, true);
        });
      });

      select(0, false);
    });
  }

  /* ---- Scroll reveal -------------------------------------------------- */

  function initReveal() {
    if (!canReveal) return;
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      });
    }, { threshold: 0, rootMargin: "0px 0px -6% 0px" });
    $$("[data-reveal]").forEach(function (el) { observer.observe(el); });
  }

  /* ---- Copy email ----------------------------------------------------- */

  function initCopyButtons() {
    $$("[data-copy]").forEach(function (button) {
      button.addEventListener("click", function () {
        copyText(button.getAttribute("data-copy")).then(function (ok) { flashCopied(button, ok); });
      });
    });
  }

  /* ---- Scoping builder ------------------------------------------------ */

  function initScoping() {
    var form = $("#scoping-form");
    if (!form) return;

    var preview = $("#brief-preview");
    var mailLink = $("#brief-email");
    var copyButton = $("#brief-copy");
    var trackSelect = $("#f-track");

    function value(name) {
      var field = form.elements[name];
      return field && field.value ? String(field.value).trim() : "";
    }

    function trackText() {
      var option = trackSelect.options[trackSelect.selectedIndex];
      return option ? option.textContent : "";
    }

    function buildBrief() {
      var rule = "----------------------------------------";
      var notes = value("notes");
      return [
        "NON-CONFIDENTIAL SCOPING BRIEF",
        "Lemma Silicon | " + FOUNDER_EMAIL,
        rule,
        "Engagement track : " + trackText(),
        "Block/interface  : " + (value("block") || "(not specified)"),
        "RTL language     : " + value("language"),
        "Approximate size : " + value("size"),
        "Execution        : " + value("execution"),
        "Target timeline  : " + value("timeline"),
        "",
        "Notes:",
        notes || "(none)",
        rule,
        "No RTL, netlists, credentials or confidential specifications are included."
      ].join("\n");
    }

    function subject() {
      var block = value("block");
      var short = trackSelect.value === "custom" ? "Custom scope" : "Track " + trackSelect.value;
      return "Scoping brief: " + short + (block ? " (" + block.slice(0, 80) + ")" : "");
    }

    function update() {
      var brief = buildBrief();
      preview.textContent = brief;
      mailLink.href = "mailto:" + FOUNDER_EMAIL +
        "?subject=" + encodeURIComponent(subject()) +
        "&body=" + encodeURIComponent(brief.replace(/\n/g, "\r\n"));
      $$(".choice", form).forEach(function (choice) {
        var input = $("input", choice);
        choice.classList.toggle("is-checked", !!input && input.checked);
      });
    }

    form.addEventListener("input", update);
    form.addEventListener("change", update);
    form.addEventListener("submit", function (event) { event.preventDefault(); });

    copyButton.addEventListener("click", function () {
      copyText(buildBrief()).then(function (ok) { flashCopied(copyButton, ok); });
    });

    function selectTrack(track) {
      var match = Array.prototype.some.call(trackSelect.options, function (o) { return o.value === track; });
      if (!match) return false;
      trackSelect.value = track;
      update();
      return true;
    }

    $$("[data-preselect]").forEach(function (link) {
      link.addEventListener("click", function (event) {
        if (!selectTrack(link.getAttribute("data-preselect"))) return;
        event.preventDefault();
        var target = $("#scoping-builder");
        target.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth", block: "start" });
        trackSelect.focus({ preventScroll: true });
        if (window.history && window.history.pushState) window.history.pushState(null, "", "#scoping-builder");
      });
    });

    var requested = /[?&]track=(0[1-4])(?:&|$)/.exec(window.location.search);
    if (requested) selectTrack(requested[1]);

    update();
    /* Browsers may restore form state after DOMContentLoaded. */
    window.addEventListener("pageshow", update);
  }

  /* ---- Boot ----------------------------------------------------------- */

  function boot() {
    initTheme();
    initDrawer();
    initTabs();
    initReveal();
    initCopyButtons();
    initScoping();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
