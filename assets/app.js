/* Lemma Silicon - site behaviour.
   Loaded synchronously in <head> so the theme is applied before first paint.
   No dependencies. Scripts make no network requests. The request builders
   write a brief in the browser; the visitor sends it by their own email. */
(function () {
  "use strict";

  var THEME_KEY = "lemma-theme";
  var ORDERS_EMAIL = "engagements@lemmasilicon.dev";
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
      var wide = window.matchMedia("(min-width: 960px)");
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

  /* ---- Copy buttons, print --------------------------------------------- */

  function initCopyButtons() {
    $$("[data-copy]").forEach(function (button) {
      button.addEventListener("click", function () {
        copyText(button.getAttribute("data-copy")).then(function (ok) { flashCopied(button, ok); });
      });
    });
    $$("[data-copy-from]").forEach(function (button) {
      var source = document.getElementById(button.getAttribute("data-copy-from"));
      if (!source) return;
      button.addEventListener("click", function () {
        copyText(source.textContent.replace(/\s*$/, "\n")).then(function (ok) { flashCopied(button, ok); });
      });
    });
  }

  function initPrint() {
    $$("[data-print]").forEach(function (button) {
      button.addEventListener("click", function () { window.print(); });
    });
  }

  /* ---- Audit request -------------------------------------------------- */

  /* ?track= in a link. The numbers are those of an older version of this site. */
  var OFFERS = ["module", "multi", "subsystem", "assurance", "founding", "partner", "additional", "custom"];
  var OLD_TRACKS = {
    "01": "module", "02": "additional", "03": "additional", "04": "additional", "05": "additional",
    appliance: "assurance", enterprise: "assurance"
  };

  var worksheetResult = "";

  function requestedOffer() {
    var found = /[?&]track=([a-z0-9]+)(?:&|$)/.exec(window.location.search);
    if (/[?&]partner=1(?:&|$)/.test(window.location.search)) return "founding";
    var name = found && (OLD_TRACKS[found[1]] || found[1]);
    return OFFERS.indexOf(name) >= 0 ? name : "";
  }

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
        "ASSESSMENT REQUEST (NON-CONFIDENTIAL)",
        "To: Lemma Silicon <" + ORDERS_EMAIL + ">",
        rule,
        "Service      : " + trackText(),
        "Module       : " + (value("block") || "(not specified)"),
        "RTL language : " + value("language"),
        "Rough size   : " + value("size"),
        "Assertions   : " + value("origin"),
        "Runs         : " + value("execution"),
        "Timeline     : " + value("timeline"),
        "Eligibility  : " + (worksheetResult || "Worksheet not used"),
        "",
        "Notes:",
        notes || "(none)",
        rule,
        "No RTL, netlists, credentials or confidential specifications are included."
      ].join("\n");
    }

    function subject() {
      var block = value("block");
      var short = {
        module: "Single-Module Assessment", multi: "Multi-Block Assessment", subsystem: "Integrated Subsystem Assessment",
        assurance: "Lemma Assurance", founding: "Founding Design Partner", partner: "Consultancy partnership", additional: "Additional capability"
      }[trackSelect.value] || "Not sure yet";
      return "Request: " + short + (block ? " (" + block.slice(0, 80) + ")" : "");
    }

    function update() {
      var brief = buildBrief();
      preview.textContent = brief;
      mailLink.href = "mailto:" + ORDERS_EMAIL +
        "?subject=" + encodeURIComponent(subject()) +
        "&body=" + encodeURIComponent(brief.replace(/\n/g, "\r\n"));
      $$(".choice", form).forEach(function (choice) {
        var input = $("input", choice);
        choice.classList.toggle("is-checked", !!input && input.checked);
      });
    }

    form.addEventListener("input", update);
    form.addEventListener("change", update);
    document.addEventListener("worksheet-used", update);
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
        var target = $("#request");
        target.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth", block: "start" });
        trackSelect.focus({ preventScroll: true });
        if (window.history && window.history.pushState) window.history.pushState(null, "", "#request");
      });
    });

    if (requestedOffer()) selectTrack(requestedOffer());

    update();
    /* Browsers may restore form state after DOMContentLoaded. */
    window.addEventListener("pageshow", update);
  }

  /* ---- Order request -------------------------------------------------- */

  function newReference() {
    var alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    var bytes = new Uint8Array(4);
    if (window.crypto && window.crypto.getRandomValues) window.crypto.getRandomValues(bytes);
    else for (var i = 0; i < 4; i++) bytes[i] = Math.floor(Math.random() * 256);
    var now = new Date();
    var day = now.getFullYear() + ("0" + (now.getMonth() + 1)).slice(-2) + ("0" + now.getDate()).slice(-2);
    return "LS-" + day + "-" + Array.prototype.map.call(bytes, function (b) { return alphabet[b % alphabet.length]; }).join("");
  }

  /* Eligibility worksheet. The questions and rules are also in tools/worksheet.html, the PDF.
     Nothing is stored and nothing is sent. */
  function initWorksheet() {
    var form = $("#worksheet-form");
    if (!form) return;

    var OUT = 2;
    var SCOPE = 1;
    var RULES = {
      scope: {
        one: [0, "One module has a fixed price."],
        multi: [0, "3 to 5 blocks with one build environment have a fixed price range."],
        subsystem: [SCOPE, "Blocks that depend on each other, or another number of blocks, are scoped with you first."]
      },
      goal: {
        effect: [0, "This is the question that Lemma Audit answers."],
        cdc: [OUT, "The structure of a crossing, metastability and timing stay with your CDC and timing tools."],
        cert: [OUT, "Lemma Audit is no certification and no sign-off."]
      },
      language: {
        sv: [0, "The front end reads Verilog and SystemVerilog."],
        mixed: [SCOPE, "Vendor cells and encrypted parts need a model that the front end can read."],
        no: [OUT, "The front end cannot read VHDL or fully encrypted RTL."]
      },
      size: {
        fit: [0, "The size is within our supported range."],
        large: [SCOPE, "Above 10,000 word-level cells we first agree which part of the logic is assessed."],
        unknown: [SCOPE, "We need the size. The free Lemma Gate prints it for you."]
      },
      clocks: {
        one: [0, "One clock is supported."],
        two: [0, "The protocol of a crossing between two clocks is supported. Its structure is not assessed."],
        many: [SCOPE, "With more than two clocks, we first look at how they are related."]
      },
      suite: {
        pass: [0, "The assertions pass today, so they can be assessed."],
        fail: [SCOPE, "Assertions that fail have to be corrected or set aside before an assessment."],
        none: [SCOPE, "There is nothing to assess yet. We can discuss how to start."]
      }
    };
    var RESULTS = [
      ["Eligible for Fixed Pricing", "status--pass"],
      ["Requires Technical Scoping", "status--gate"],
      ["Outside Current Scope", "status--fail"]
    ];
    var PRICES = { one: "Single-Module Assessment, from $2,500", multi: "Multi-Block Assessment, $6,500 – $12,000" };
    var use = $("#w-use");
    var status = $("#w-status");

    function assess() {
      var found = Object.keys(RULES).map(function (name) { return RULES[name][form.elements[name].value]; });
      var level = Math.max.apply(null, found.map(function (rule) { return rule[0]; }));
      return { level: level, reasons: found.filter(function (rule) { return rule[0] === level; }).map(function (rule) { return rule[1]; }) };
    }

    function update() {
      var result = assess();
      var scope = form.elements.scope.value;
      status.textContent = RESULTS[result.level][0];
      status.className = "status " + RESULTS[result.level][1];
      $("#w-price").textContent = result.level === 0 ? PRICES[scope] :
        result.level === SCOPE ? "Custom scoped. The scoping call costs nothing." : "We would tell you so at no cost.";
      var list = $("#w-reasons");
      list.textContent = "";
      result.reasons.forEach(function (reason) {
        var item = document.createElement("li");
        item.textContent = reason;
        list.appendChild(item);
      });
    }

    use.addEventListener("click", function () {
      var result = assess();
      var scope = form.elements.scope.value;
      worksheetResult = RESULTS[result.level][0];
      var select = $("#f-track");
      if (select) select.value = result.level === OUT ? "custom" : { one: "module", multi: "multi", subsystem: "subsystem" }[scope];
      document.dispatchEvent(new Event("worksheet-used"));
    });
    form.addEventListener("input", update);
    form.addEventListener("change", update);
    form.addEventListener("submit", function (event) { event.preventDefault(); });
    update();
    window.addEventListener("pageshow", update);
  }

  function initOrder() {
    var form = $("#order-form");
    if (!form) return;

    var reference = newReference();
    var preview = $("#o-preview");
    var mailLink = $("#o-mail");
    var copyButton = $("#o-copy");

    function value(name) {
      var field = form.elements[name];
      return field && field.value ? String(field.value).trim() : "";
    }

    function orderText() {
      var lines = [
        "NON-CONFIDENTIAL SCOPING BRIEF " + reference,
        "To: Lemma Silicon <" + ORDERS_EMAIL + ">",
        "",
        "Service            : " + (value("service") || "Not sure yet: please advise"),
        "Block or interface : " + (value("block") || "(not specified)"),
        "RTL language       : " + value("language"),
        "Approximate size   : " + value("size"),
        "Execution          : " + value("execution"),
        "Timeline           : " + value("timeline")
      ];
      lines.push(
        "",
        "Goal and notes:",
        value("notes") || "(none)",
        "",
        "Name    : " + (value("contact") || "(not given)"),
        "Company : " + (value("company") || "(not given)"),
        "Role    : " + (value("role") || "(not given)"),
        "",
        "No RTL, netlists, credentials or confidential specifications are included."
      );
      return lines.join("\n");
    }

    function subject() {
      var chosen = $('input[name="service"]:checked', form);
      var track = chosen && chosen.getAttribute("data-track");
      var who = value("company") || value("contact");
      return "Scoping brief " + reference + " | " +
        (track && track !== "custom" ? value("service") : "Service to be advised") +
        (who ? " | " + who.slice(0, 60) : "");
    }

    function show(id, text) {
      var el = $(id);
      if (el) el.textContent = text;
    }

    function update() {
      var brief = orderText();
      var chosen = $('input[name="service"]:checked', form);
      preview.textContent = brief;
      show("#s-reference", reference);
      show("#s-service", value("service") || "Not chosen yet");
      show("#s-fee", (chosen && chosen.getAttribute("data-band")) || "Quoted after the screen");
      show("#s-design", value("language") + " · " + value("size").toLowerCase());
      show("#s-timeline", value("timeline"));
      mailLink.href = "mailto:" + ORDERS_EMAIL +
        "?subject=" + encodeURIComponent(subject()) +
        "&body=" + encodeURIComponent(brief.replace(/\n/g, "\r\n"));
      $$(".pick-item", form).forEach(function (item) {
        item.classList.toggle("is-checked", $("input", item).checked);
      });
    }

    if (requestedOffer()) {
      var radio = $('input[data-track="' + requestedOffer() + '"]', form);
      if (radio) radio.checked = true;
    }

    form.addEventListener("input", update);
    form.addEventListener("change", update);
    /* The brief is never posted anywhere; Enter must not reload the page. */
    form.addEventListener("submit", function (event) { event.preventDefault(); });

    copyButton.addEventListener("click", function () {
      copyText(orderText()).then(function (ok) { flashCopied(copyButton, ok); });
    });

    /* Browsers may restore form state after DOMContentLoaded. */
    window.addEventListener("pageshow", update);
    update();
  }

  /* ---- Boot ----------------------------------------------------------- */

  function boot() {
    initTheme();
    initDrawer();
    initTabs();
    initReveal();
    initCopyButtons();
    initPrint();
    initScoping();
    initWorksheet();
    initOrder();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
