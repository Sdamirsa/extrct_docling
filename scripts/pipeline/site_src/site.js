/* The pipeline site: draws one release at a time from the JSON embedded in
   the page (scripts/pipeline/build_site.py). No fetch, no library. The
   command of the GPU picker is concatenated from the argument lists the
   builder wrote (picker.knobs[].options[].args, picker.figure_data[].args),
   which the tests parse through amir-batch. */
(function () {
  "use strict";

  function readJson(id) {
    var node = document.getElementById(id);
    return node ? JSON.parse(node.textContent) : null;
  }

  var SITE = readJson("site-data");
  var TEMPLATES = readJson("templates-data") || {};
  var NOTES = readJson("notes-data") || {};
  var VIEWS = {};
  SITE.versions.forEach(function (view) { VIEWS[view.version] = view; });
  var main = document.getElementById("main");
  var select = document.getElementById("version");
  var themeButton = document.getElementById("theme");
  var current = null;

  // --- small helpers ---------------------------------------------------------

  function h(tag, attrs) {
    var node = document.createElement(tag);
    var key;
    for (key in attrs || {}) {
      var value = attrs[key];
      if (value === null || value === undefined || value === false) continue;
      if (key === "text") node.textContent = value;
      else if (key === "class") node.className = value;
      else if (key.slice(0, 2) === "on") node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
    for (var i = 2; i < arguments.length; i++) append(node, arguments[i]);
    return node;
  }

  function append(node, child) {
    if (child === null || child === undefined || child === false) return;
    if (Array.isArray(child)) { child.forEach(function (c) { append(node, c); }); return; }
    node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
  }

  // Text with `code` spans, as the notes and the catalogue write it.
  function rich(text) {
    var parts = String(text).split("`");
    return parts.map(function (part, index) {
      return index % 2 ? h("code", { text: part }) : document.createTextNode(part);
    });
  }

  function link(label, url) {
    var external = /^https?:/.test(url);
    return h("a", { href: url, text: label, rel: external ? "noopener" : null });
  }

  function short(version) {
    var cut = version.lastIndexOf("-");
    return cut < 0 ? version : version.slice(cut + 1);
  }

  function same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }

  function shown(value) {
    if (value === true) return "on";
    if (value === false) return "off";
    if (value === null || value === undefined) return "none";
    if (Array.isArray(value)) return value.length ? value.join(", ") : "(empty)";
    return String(value);
  }

  // JSON as a reader scans it: a space after each comma of a list.
  function json(value) {
    if (Array.isArray(value)) return "[" + value.map(json).join(", ") + "]";
    return JSON.stringify(value);
  }

  function shellWord(word) {
    if (word === "") return "''";
    return /^[A-Za-z0-9_\/.:=,@+%-]+$/.test(word) ? word : "'" + word.replace(/'/g, "'\\''") + "'";
  }

  function section(id, title) {
    var node = h("section", { class: "card", id: id, "aria-labelledby": id + "-h" });
    node.appendChild(h("h2", { id: id + "-h", text: title }));
    return node;
  }

  var reducedMotion = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;

  function scrollToNode(node, block) {
    node.scrollIntoView({ behavior: reducedMotion && reducedMotion.matches ? "auto" : "smooth", block: block || "start" });
  }

  // The sticky header's height, so a section scrolled to starts below it
  // (scroll-margin-top in site.css); 0 where the header scrolls away.
  var header = document.querySelector(".top");
  function measureHeader() {
    var sticky = window.getComputedStyle(header).position === "sticky";
    document.documentElement.style.setProperty("--head", (sticky ? header.offsetHeight : 0) + "px");
  }
  window.addEventListener("resize", measureHeader);
  measureHeader();

  // Scroll to a section of this release and move the focus to its heading.
  function jumpTo(id) {
    scrollToNode(document.getElementById(id));
    var heading = document.getElementById(id + "-h");
    if (heading) { heading.setAttribute("tabindex", "-1"); heading.focus({ preventScroll: true }); }
  }

  // --- theme -----------------------------------------------------------------

  var THEME_KEY = "extrct-pipeline-theme";
  var THEMES = ["system", "light", "dark"];

  function applyTheme(mode) {
    if (mode === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = mode;
    themeButton.textContent = "Theme: " + mode;
    themeButton.setAttribute("aria-label", "Colour theme: " + mode + ". Change it");
  }

  function storedTheme() {
    try {
      var mode = window.localStorage.getItem(THEME_KEY);
      return THEMES.indexOf(mode) >= 0 ? mode : "system";
    } catch (e) {
      return "system";
    }
  }

  themeButton.addEventListener("click", function () {
    var mode = THEMES[(THEMES.indexOf(storedTheme()) + 1) % THEMES.length];
    try { window.localStorage.setItem(THEME_KEY, mode); } catch (e) { /* private window */ }
    applyTheme(mode);
  });
  applyTheme(storedTheme());

  // --- what this is ------------------------------------------------------------

  function about(hasPicker) {
    var node = h("section", { class: "card about", "aria-labelledby": "about-h" });
    var framed = SITE.versions.filter(function (v) { return v.template; });
    var first = framed.length ? short(framed[framed.length - 1].version) : null;
    function jump(id, label) {
      return h("button", { type: "button", class: "linkish", text: label, onclick: function () { jumpTo(id); } });
    }
    node.appendChild(h("h1", { id: "about-h", text: "extrct_docling pipeline" }));
    node.appendChild(h("p", null, "extrct_docling is a fork of ", link("Docling", "https://github.com/docling-project/docling"),
      " that turns one PDF into one folder an AI agent (or a tired human) can use: the manuscript as one HTML file, " +
      "JSONL for chunks, tables and figures, a page viewer, a self-check and a record of how it was made. " +
      "This page shows each release: its steps, settings and defaults, and its release notes."));
    var repoFile = SITE.repo + "/blob/" + SITE.branch + "/";
    node.appendChild(h("ol", { class: "start" },
      h("li", null, "Install it with the README's ", link("Quick start", repoFile + "README.md#quick-start"),
        " (uv and Python 3.10+); Windows, macOS and the default models: ", link("RUN.md § Install", repoFile + "RUN.md#install"), "."),
      h("li", null, hasPicker ? jump("gpu", "Pick a config for your GPU") : link("Pick a config for your GPU", "#/" + SITE.latest),
        hasPicker ? " and copy its command." : " in the latest release and copy its command."),
      SITE.showcase ? h("li", null, jump("showcase", "See the showcase"),
        ": one paper converted with each config, with the numbers of each run.") : null,
      h("li", null, "Other releases: the Release menu at the top. Each has its release notes" +
        (first ? ", and from " + first + " on its pipeline and settings." : "."))));
    return node;
  }

  // --- the release ------------------------------------------------------------

  function intro(view, template) {
    var node = h("section", { class: "card release", "aria-labelledby": "release-h" });
    node.appendChild(h("h2", { id: "release-h", text: "Release " + view.version }));
    node.appendChild(h("p", { class: "meta" },
      h("span", { text: view.date }),
      h("span", { text: "Docling " + view.docling_base }),
      h("span", null, "tag ", link(view.tag, view.tag_url)),
      view.version === SITE.latest ? h("span", { text: "the latest release" }) : null));
    if (view.headline) node.appendChild(h("p", { class: "headline" }, rich(view.headline)));
    if (template) {
      var rows = Object.keys(template.packages).map(function (name) {
        return h("tr", null, h("td", null, h("code", { text: name })),
          h("td", { text: template.packages[name] || "not installed" }));
      });
      node.appendChild(h("details", { class: "fold" }, h("summary", { text: "How this template was made, and the package versions" }),
        h("p", { class: "small muted" }, "Template " + template.origin.replace(/_/g, " ") + ": " + template.origin_note),
        h("div", { class: "scroll" }, h("table", null,
          h("thead", null, h("tr", null, h("th", { text: "Package" }), h("th", { text: "Version" }))),
          h("tbody", null, rows)))));
    } else {
      node.appendChild(h("div", { class: "notice", role: "note" },
        h("p", null, h("strong", { text: "Pipeline not reconstructed for this release." }),
          " Its steps, settings and defaults were not written down as a template; see the code at the tag: ",
          link(view.tag, view.tag_url), "."),
        h("p", { class: "small" }, "Templates start with the release whose code they were generated from; " +
          "the release notes below were reconstructed from the repository's records.")));
    }
    var jumps = [["pipeline", "The pipeline"], ["gpu", "Pick a config for your GPU"],
      ["showcase", "Showcase"], ["defaults", "Defaults you don't see"], ["changes", "Changes"], ["notes", "Release notes"], ["links", "Links"]];
    var nav = h("nav", { class: "jump", "aria-label": "Sections of this release" });
    node.appendChild(nav);
    node.appendChild(h("details", null, h("summary", { text: "All releases (" + SITE.versions.length + ")" }),
      h("ul", { class: "versions" }, SITE.versions.map(function (other) {
        return h("li", null, link(other.version, "#/" + other.version), " · ",
          h("span", { class: "muted", text: other.date }),
          other.headline ? h("div", { class: "small" }, rich(other.headline)) : null);
      }))));
    return { node: node, fillJumps: function () {
      jumps.forEach(function (jump) {
        if (!document.getElementById(jump[0])) return;
        nav.appendChild(h("button", { type: "button", text: jump[1], onclick: function () { jumpTo(jump[0]); } }));
      });
    } };
  }

  // --- the graph --------------------------------------------------------------

  function modelLine(step) {
    var names = [];
    for (var i = 0; i < step.models.length; i++) {
      var model = step.models[i];
      var name = model.name;
      if (!name || name.indexOf("_") >= 0) name = model.repo_id ? model.repo_id.split("/").pop() : null;
      if (!name || name.length > 30) return step.models.length + " models";
      if (names.indexOf(name) < 0) names.push(name);
    }
    var line = names.join(" · ");
    return names.length && line.length <= 40 ? line : (names.length ? step.models.length + " models" : null);
  }

  function drawnStep(view, key) {
    if (!key || view.not_drawn.indexOf(key) >= 0) return null;
    return view.step_titles[key] || key;
  }

  function knobTitle(template, id) {
    var knob = template.knobs.filter(function (k) { return k.id === id; })[0];
    return knob ? knob.title : id;
  }

  function conditionText(template, condition) {
    var words = { eq: "is", ne: "is not", "in": "is one of" };
    return knobTitle(template, condition.knob) + " " + words[condition.op] + " " + shown(condition.value);
  }

  var DEFAULT_STATES = {
    ran: "runs",
    skipped: "off unless turned on",
    optional: "only on request: a step or a converter of its own"
  };

  function pipeline(view, template, picker) {
    var node = section("pipeline", "The pipeline");
    node.appendChild(h("p", { class: "muted" },
      "Every step as " + view.version + " runs it, phase by phase. Choose a step for what it does, " +
      "its models, its settings and its code."));
    var legend = h("ul", { class: "legend", "aria-label": "Legend" });
    Object.keys(template.owners).forEach(function (key) {
      legend.appendChild(h("li", { class: "o-" + key }, h("span", { class: "swatch", "aria-hidden": "true" }),
        template.owners[key].label));
    });
    legend.appendChild(h("li", null, h("span", { class: "swatch off", "aria-hidden": "true" }),
      "dashed: off by default"));
    legend.appendChild(h("li", null, h("span", { class: "swatch inactive", "aria-hidden": "true" }),
      "grey: does not run with the settings in the GPU picker"));
    node.appendChild(legend);
    var phases = h("ol", { class: "phases" });
    var card = h("div", { class: "stepcard", id: "stepcard", "aria-live": "polite" },
      h("p", { class: "muted", text: "Choose a step above to see what it does." }));
    var buttons = [];
    template.phases.forEach(function (phase, index) {
      // view.not_drawn: provenance's fallback card for old bundles, not a pipeline step.
      var steps = template.steps.filter(function (step) {
        return step.phase === phase.key && view.not_drawn.indexOf(step.key) < 0;
      });
      if (!steps.length) return;
      var list = h("ul", { class: "steps" });
      steps.forEach(function (step) {
        var off = step.default_state !== "ran";
        var models = modelLine(step);
        var owner = h("span", { class: "o" });
        var button = h("button", {
          type: "button",
          class: "step o-" + step.owner + (off ? " off" : ""),
          "aria-pressed": "false",
          "aria-controls": "stepcard",
          onclick: function () {
            buttons.forEach(function (b) { b.button.setAttribute("aria-pressed", String(b.button === button)); });
            picker.openStep = step.key;
            card.replaceChildren(stepCard(view, template, step, picker));
            // On a phone the card is below every phase, far off screen.
            scrollToNode(card, "nearest");
          }
        }, h("span", { class: "t", text: step.title }), models ? h("span", { class: "m", text: models }) : null, owner);
        buttons.push({ button: button, step: step, owner: owner, off: off });
        list.appendChild(h("li", null, button));
      });
      phases.appendChild(h("li", { class: "phase" },
        h("h3", null, h("span", { class: "num", text: String(index + 1) }), phase.title),
        h("p", { class: "sub", text: phase.subtitle }), list));
    });
    node.appendChild(h("div", { class: "scroll" }, phases));
    node.appendChild(card);
    picker.refreshGraph = function () {
      buttons.forEach(function (b) {
        var runs = picker.runs(b.step);
        b.button.classList.toggle("inactive", !runs);
        var words = [template.owners[b.step.owner].label];
        if (b.off) words.push("off by default");
        if (!runs) words.push("not run with these settings");
        b.owner.textContent = words.join(" · ");
      });
      if (picker.openStep) {
        var open = buttons.filter(function (b) { return b.step.key === picker.openStep; })[0];
        if (open) card.replaceChildren(stepCard(view, template, open.step, picker));
      }
    };
    return node;
  }

  function howSet(knob) {
    if (knob.exposure === "cli" && knob.cli) {
      var flags = [h("code", { text: knob.cli.flag })];
      if (knob.cli.off_flag) flags.push(" / ", h("code", { text: knob.cli.off_flag }));
      return [knob.cli.app, " "].concat(flags);
    }
    if (knob.exposure === "engine_kwarg") return ["PdfEngine(", h("code", { text: knob.engine_kwarg + "=…" }), ")"];
    if (knob.exposure === "figure_data_config") return ["figure-to-data config: ", h("code", { text: knob.config_key })];
    if (knob.exposure === "docling_option") return ["Docling option, set by the engine"];
    return ["a constant in the code"];
  }

  function hfLink(model) {
    if (!model.repo_id) return h("span", { text: model.name || "" });
    var url = "https://huggingface.co/" + model.repo_id;
    var label = model.repo_id;
    if (model.revision && model.revision !== "main") {
      url += "/tree/" + model.revision;
      label += " @ " + model.revision.slice(0, 12);
    }
    return link(label, url);
  }

  function stepCard(view, template, step, picker) {
    var phase = template.phases.filter(function (p) { return p.key === step.phase; })[0];
    var owner = template.owners[step.owner];
    var nodes = [h("h3", { text: step.title }),
      h("p", { class: "badge o-" + step.owner }, h("span", { class: "swatch", "aria-hidden": "true" }),
        owner.label + " · phase: " + (phase ? phase.title : step.phase)),
      h("p", null, rich(step.does))];
    var facts = h("dl", { class: "facts" });
    function fact(term, value) { facts.appendChild(h("dt", { text: term })); facts.appendChild(h("dd", null, value)); }
    if (step.patch) fact("Changed in this fork", rich(step.patch));
    fact("Since", step.since ? "this fork's " + step.since : "Docling's own step");
    fact("Under the defaults", DEFAULT_STATES[step.default_state] || step.default_state);
    fact("Runs when", step.runs_when.length
      ? step.runs_when.map(function (c) { return conditionText(template, c); }).join("; or ")
      : "whenever it is reached");
    fact("With the picker's settings", picker.runs(step) ? "runs" : "does not run");
    var code = step.code ? view.code_links[step.code] || [] : [];
    if (code.length) {
      fact("Code at " + view.tag, code.map(function (c, i) { return [i ? ", " : "", link(c.label, c.url)]; }));
    }
    nodes.push(facts);
    if (step.models.length) {
      nodes.push(h("h4", { text: "Models" }), h("ul", null, step.models.map(function (model) {
        var name = model.name && model.repo_id ? model.name + ": " : "";
        return h("li", null, model.role + " — " + name, hfLink(model));
      })));
    }
    var knobs = template.knobs.filter(function (k) { return step.knobs.indexOf(k.id) >= 0; });
    if (knobs.length) {
      nodes.push(h("h4", { text: "Settings of this step" }), h("div", { class: "scroll" }, h("table", null,
        h("thead", null, h("tr", null, ["Setting", "How it is set", "Default", "What it does"].map(function (t) {
          return h("th", { scope: "col", text: t });
        }))),
        h("tbody", null, knobs.map(function (knob) {
          return h("tr", null, h("td", null, h("strong", { text: knob.title }), h("br"), h("code", { text: knob.id })),
            h("td", null, howSet(knob)), h("td", null, h("code", { text: json(knob.default) })),
            h("td", null, rich(knob.does)));
        })))));
    }
    return h("div", null, nodes);
  }

  // --- the GPU picker -----------------------------------------------------------

  function makePicker(view, template) {
    var data = view.picker;
    var state = { values: {}, fd: "none", input: "papers/", spark: false };
    var knobs = {};
    data.knobs.forEach(function (knob) { knobs[knob.id] = knob; });
    var defaults = {};
    template.knobs.forEach(function (knob) { defaults[knob.id] = knob.default; });

    function setPreset(preset) {
      data.knobs.forEach(function (knob) {
        var value = preset.values[knob.id];
        state.values[knob.id] = knob.kind === "number" ? String(value) : value;
      });
      state.fd = preset.figure_data;
    }

    function knobArgs(knob) {
      var value = state.values[knob.id];
      if (knob.kind === "number") {
        var text = String(value).trim();
        var number = Number(text);
        if (text === "" || !isFinite(number) || (knob.integer && Math.floor(number) !== number)) return null;
        return number === Number(knob.default) ? [] : [knob.flag, text];
      }
      var option = knob.options.filter(function (o) { return same(o.value, value); })[0];
      return option ? option.args : [];
    }

    function args() {
      var found = [];
      data.knobs.forEach(function (knob) { found = found.concat(knobArgs(knob) || []); });
      var choice = data.figure_data.filter(function (c) { return c.id === state.fd; })[0];
      return found.concat(choice ? choice.args : []);
    }

    function value(id) {
      var knob = knobs[id];
      if (knob) return knob.kind === "number" ? Number(state.values[id]) : state.values[id];
      if (id === "figure_data") return state.fd === "none" ? "off" : state.fd;
      return defaults[id];
    }

    function holds(condition) {
      var current = value(condition.knob);
      if (condition.op === "eq") return same(current, condition.value);
      if (condition.op === "ne") return !same(current, condition.value);
      return condition.value.some(function (v) { return same(current, v); });
    }

    var defaultPreset = data.presets.filter(function (p) { return p.args.length === 0; })[0] || data.presets[0];
    if (defaultPreset) setPreset(defaultPreset);
    else data.knobs.forEach(function (knob) { state.values[knob.id] = knob.default; });

    return {
      data: data,
      state: state,
      args: args,
      knobArgs: knobArgs,
      setPreset: setPreset,
      runs: function (step) { return !step.runs_when.length || step.runs_when.some(holds); },
      match: function () {
        var now = args();
        return data.presets.filter(function (p) { return same(p.args, now); })[0] || null;
      },
      openStep: null,
      refreshGraph: function () {}
    };
  }

  function gpu(view, template, picker) {
    var data = picker.data;
    var state = picker.state;
    var node = section("gpu", "Pick a config for your GPU");
    var machines = data.presets.filter(function (p) { return p.measured; }).map(function (p) { return p.measured.machine; })
      .filter(function (machine, i, all) { return all.indexOf(machine) === i; });
    var untested = data.presets.every(function (p) { return !p.tested_on_discrete_card; });
    var count = ["No", "One", "Two", "Three", "Four", "Five", "Six"][data.presets.length] || String(data.presets.length);
    node.appendChild(h("p", null, count + " tiers, ",
      machines.length === 1 ? "each measured on one machine: " + machines[0]
        : "each measured on the machine it names", ". ",
      untested ? h("strong", { text: "Not tested on discrete cards." }) : null,
      " Pick the tier of your GPU and copy the command; change any setting below it and the command follows."));
    var tiers = h("div", { class: "tiers", role: "group", "aria-label": "GPU tiers" });
    picker.choose = function (preset) {
      picker.setPreset(preset);
      drawControls();
      update();
    };
    var tierButtons = data.presets.map(function (preset) {
      var button = h("button", { type: "button", class: "tier", "aria-pressed": "false", onclick: function () {
        picker.choose(preset);
      } }, h("span", { class: "big", text: preset.title }),
      h("span", { class: "small", text: preset.measured ? "measured peak " + preset.measured.peak_gib + " GiB" : "not measured" }));
      tiers.appendChild(button);
      return { button: button, preset: preset };
    });
    node.appendChild(tiers);

    var settings = h("fieldset", null, h("legend", { text: "Settings (amir-batch options)" }));
    var choices = h("fieldset", null, h("legend", { text: "Figure to data: the numbers behind the charts" }));

    var cmd = h("code");
    var status = h("p", { class: "status", "aria-live": "polite" });
    var measure = h("div", { class: "measure", "aria-live": "polite" });
    var input = h("input", { type: "text", id: "inputs", value: state.input, spellcheck: "false",
      oninput: function () { state.input = input.value; update(); } });
    var spark = h("input", { type: "checkbox", id: "spark", onchange: function () { state.spark = spark.checked; update(); } });
    var pre = h("pre", { class: "cmd" }, cmd);
    var copy = h("button", { type: "button", class: "copy", text: "Copy the command", onclick: function () {
      var text = cmd.textContent;
      function fallback() {
        var range = document.createRange();
        range.selectNodeContents(cmd);
        var selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        status.textContent = "Selected: press Ctrl+C (or Cmd+C) to copy.";
      }
      try {
        navigator.clipboard.writeText(text).then(function () { status.textContent = "Copied."; }, fallback);
      } catch (e) {
        fallback();
      }
    } });
    node.appendChild(h("h3", { text: "The command" }));
    node.appendChild(h("div", { class: "cmdrow" },
      h("label", { for: "inputs", text: "Your PDFs or a folder" }), input,
      h("span", null, spark, " ", h("label", { for: "spark", text: "DGX Spark / Linux aarch64" }))));
    node.appendChild(pre);
    node.appendChild(h("div", { class: "cmdrow" }, copy));
    node.appendChild(status);
    node.appendChild(h("p", { class: "small muted" },
      "On the DGX Spark (Linux aarch64) CUDA torch is installed by hand and every command runs as ",
      h("code", { text: "uv run --no-sync" }), ": a plain ", h("code", { text: "uv run" }),
      " syncs the environment and puts the PyPI torch back. Output goes to ", h("code", { text: "out/<PDF name>/" }), "."));
    node.appendChild(measure);
    node.appendChild(settings);
    node.appendChild(choices);

    function control(knob) {
      var id = "k-" + knob.id;
      var box = h("div", { class: "knob" });
      var field;
      if (knob.kind === "bool") {
        field = h("input", { type: "checkbox", id: id, role: "switch", onchange: function () {
          state.values[knob.id] = field.checked; update();
        } });
        field.checked = !!state.values[knob.id];
      } else if (knob.kind === "choice") {
        field = h("select", { id: id, onchange: function () {
          state.values[knob.id] = knob.options[field.selectedIndex].value; update();
        } }, knob.options.map(function (option) {
          return h("option", { text: option.label + (same(option.value, knob.default) ? " (default)" : "") });
        }));
        knob.options.forEach(function (option, index) { if (same(option.value, state.values[knob.id])) field.selectedIndex = index; });
      } else {
        field = h("input", { type: "number", id: id, step: knob.integer ? "1" : "any", inputmode: "decimal",
          value: String(state.values[knob.id]), oninput: function () { state.values[knob.id] = field.value; update(); } });
      }
      var stepTitle = drawnStep(view, knob.step);
      box.appendChild(h("div", { class: "row" }, h("label", { for: id, text: knob.title }), field));
      box.appendChild(h("p", { class: "does" }, rich(knob.does)));
      var note = h("p", { class: "does" }, "default: " + shown(knob.default), stepTitle ? " · step: " + stepTitle : "");
      box.appendChild(note);
      return { box: box, knob: knob, note: note, field: field };
    }

    var controls = [];
    function drawControls() {
      settings.replaceChildren(h("legend", { text: "Settings (amir-batch options)" }));
      controls = [];
      [["conversion", "The conversion"], ["batch", "How the batch runs"]].forEach(function (group) {
        var members = data.knobs.filter(function (k) { return k.group === group[0]; });
        if (!members.length) return;
        var grid = h("div", { class: "knobs" });
        members.forEach(function (knob) { var c = control(knob); controls.push(c); grid.appendChild(c.box); });
        settings.appendChild(h("h3", { text: group[1] }));
        settings.appendChild(grid);
      });
      choices.replaceChildren(h("legend", { text: "Figure to data: the numbers behind the charts" }));
      var list = h("div", { class: "choices" });
      data.figure_data.forEach(function (choice) {
        var id = "fd-" + choice.id;
        var radio = h("input", { type: "radio", name: "figure-data", id: id, value: choice.id, onchange: function () {
          state.fd = choice.id; update();
        } });
        radio.checked = state.fd === choice.id;
        var about = [h("label", { for: id, text: choice.title }), h("p", null, rich(choice.needs))];
        if (choice.url) {
          about.push(h("p", null, link(choice.path, choice.url), " · ",
            h("code", { text: choice.args.join(" ") })));
        }
        if (choice.evidence.length) {
          about.push(h("p", null, "Evidence: ", choice.evidence.map(function (e, i) {
            return [i ? " · " : "", link(e.label, e.url)];
          })));
        }
        list.appendChild(h("div", { class: "choice", "data-id": choice.id }, radio, h("div", null, about)));
      });
      choices.appendChild(list);
      if (data.config_note) choices.appendChild(h("p", { class: "small muted" }, rich(data.config_note)));
    }

    function measured(preset) {
      var m = preset.measured;
      var parts = [h("p", null, h("strong", { text: "Measured tier: " + preset.title + "." }))];
      if (m) {
        parts.push(h("p", null, "Peak GPU memory of the conversion: ", h("strong", { text: m.peak_gib + " GiB" }),
          " (" + m.peak_measured + ")."));
        parts.push(h("p", null, "Time: ", h("strong", { text: m.minutes + " min" }), " for a " + m.pages +
          "-page paper, release " + m.minutes_release + (m.minutes_note ? " (" + m.minutes_note + ")" : "") + "."));
        parts.push(h("p", null, "Machine: " + m.machine + "."));
        if (m.evidence.length) {
          parts.push(h("p", { class: "small" }, "Evidence: ", m.evidence.map(function (e, i) {
            return [i ? " · " : "", link(e.label, e.url)];
          })));
        }
      }
      if (!preset.tested_on_discrete_card) parts.push(h("p", { class: "small" }, "Not tested on discrete cards."));
      if (preset.figure_data_note) parts.push(h("p", { class: "small" }, rich(preset.figure_data_note)));
      return parts;
    }

    function update() {
      var match = picker.match();
      tierButtons.forEach(function (t) { t.button.setAttribute("aria-pressed", String(match === t.preset)); });
      controls.forEach(function (c) {
        var own = picker.knobArgs(c.knob);
        c.box.classList.toggle("changed", own === null || own.length > 0);
        var words = "default: " + shown(c.knob.default);
        if (own === null) words += " · not a valid " + (c.knob.integer ? "whole number" : "number") + ": left out";
        else if (own.length) words += " · changed";
        var stepTitle = drawnStep(view, c.knob.step);
        c.note.textContent = words + (stepTitle ? " · step: " + stepTitle : "");
      });
      Array.prototype.forEach.call(choices.querySelectorAll(".choice"), function (box) {
        box.classList.toggle("on", box.getAttribute("data-id") === state.fd);
      });
      var command = data.command.slice();
      if (state.spark) command.splice(command.indexOf("run") + 1, 0, "--no-sync");
      var words = command.concat([state.input.trim() || "papers/"], data.output, picker.args());
      cmd.textContent = words.map(shellWord).join(" ");
      status.textContent = "";
      measure.replaceChildren.apply(measure, match ? measured(match) : [
        h("p", null, h("strong", { text: "Peak memory: not measured" }),
          " for this combination. The tiers above are the measured ones; choose one to see its numbers.")]);
      picker.refreshGraph();
    }

    drawControls();
    picker.update = update;
    return node;
  }

  // --- the showcase ----------------------------------------------------------------

  function showcase(view, picker) {
    var data = SITE.showcase;
    if (!data) return null;
    var paper = data.paper;
    var node = section("showcase", "Showcase: one paper, each config");
    node.appendChild(h("p", null, "The maintainer's own paper, converted with each config. Every number on a card is read from " +
      "that folder's ", h("code", { text: "run.json" }), " when this site is built; the times are of the machine and release it names. " +
      "A card's GPU tier is the smallest tier of the release that made it whose conversion settings it ran with, so a card of an earlier release can name a tier the picker above no longer has."));
    node.appendChild(h("p", { class: "cite" }, paper.authors + " ", h("cite", { text: paper.title }), ". " + paper.journal + ". ",
      link("doi:" + paper.doi, paper.doi_url), " · preprint ", link(paper.arxiv, paper.arxiv_url), " · ",
      link("this copy (PDF)", data.pdf_url), " · ", link("the showcase README", data.readme_url)));
    node.appendChild(h("div", { class: "notice", role: "note" },
      h("p", null, h("strong", { text: "Licence: " + data.licence + "." }), " The paper and its conversions are under ",
        link(data.licence, data.licence_url), " (© The Author(s)), not this repository's MIT licence; see ",
        link("showcase/LICENSE", data.licence_file_url), "."),
      h("p", { class: "small" }, data.redaction)));
    if (!data.cards.length) {
      node.appendChild(h("p", { class: "muted", text: "No showcase folder was converted when this site was built." }));
      return node;
    }
    var presets = picker ? picker.data.presets : [];
    node.appendChild(h("div", { class: "shows" }, data.cards.map(function (card) {
      var facts = h("dl", { class: "facts" });
      function fact(term, value) { facts.appendChild(h("dt", { text: term })); facts.appendChild(h("dd", null, value)); }
      var tierPreset = card.tier ? presets.filter(function (p) { return p.id === card.tier.id; })[0] : null;
      var tierLine = h("p", { class: "tier-line" }, "GPU tier: ", card.tier ? [h("strong", { text: card.tier.title }),
        card.tier.peak_gib !== null ? " · measured peak " + card.tier.peak_gib + " GiB" : ""] : "no tier of this release");
      fact("Pages", String(card.pages));
      fact("Pictures", String(card.pictures));
      fact("Tables", String(card.tables));
      fact("Conversion", card.minutes + " min (" + card.seconds + " s)");
      fact("Figure descriptions", h("code", { text: card.picture_description }));
      fact("Granite-Vision tables", card.granite_vision_tables ? "on" : "off");
      var reading = card.reading;
      if (reading) {
        fact("Figure reading", [reading.model ? h("code", { text: reading.model }) : "a model", " (" + reading.method + ")"]);
        fact("Values read", reading.values + ", from " + reading.figures_read + " of " + reading.figures + " figures");
        fact("Reading time", reading.minutes + " min (" + reading.seconds + " s)");
        fact("Cost", reading.cost_usd !== null ? reading.cost_usd.toFixed(2) + " USD, as the endpoint reported it"
          : reading.method === "ollama" ? "none: the model ran on this machine" : "not reported");
      }
      var commands = card.commands.map(function (command) { return h("pre", { class: "cmd" }, h("code", { text: command })); });
      var actions = h("p", { class: "show-links" },
        card.viewer ? link("Open the viewer (" + card.viewer_mb + " MB, one file)", card.viewer) : null,
        link("The folder on GitHub", card.folder_url));
      return h("article", { class: "show", "aria-labelledby": "show-" + card.folder.replace(/\W/g, "-") },
        h("h3", { id: "show-" + card.folder.replace(/\W/g, "-"), text: card.title }),
        tierLine,
        h("p", { class: "meta" }, h("code", { text: "showcase/" + card.folder + "/" }),
          h("span", null, "made by ", link(card.release, card.release_url),
            card.release !== view.tag ? h("span", { text: " (not the release above)" }) : null)),
        h("p", { class: "small" }, card.about),
        h("p", { class: "small muted", text: card.commands.length > 1 ? "Commands, in order" : "Command" }),
        commands, facts,
        tierPreset ? h("p", null, h("button", { type: "button", class: "ghost small", onclick: function () {
          picker.choose(tierPreset);
          scrollToNode(document.getElementById("gpu"));
        } }, "Set the picker to " + card.tier.title)) : null,
        actions);
    })));
    return node;
  }

  // --- defaults you don't see ----------------------------------------------------

  function leaves(value, path, rows) {
    if (value && typeof value === "object" && !Array.isArray(value) && Object.keys(value).length) {
      Object.keys(value).forEach(function (key) { leaves(value[key], path + "." + key, rows); });
    } else {
      rows.push({ path: path, value: value });
    }
    return rows;
  }

  function defaults(view, template) {
    var node = section("defaults", "Defaults you don't see");
    var hidden = template.hidden_defaults;
    var byRecord = {};
    var byOption = {};
    template.knobs.forEach(function (knob) {
      if (knob.record_path) byRecord[knob.record_path] = { kind: "setting", item: knob };
      if (knob.option_field) byOption[knob.option_field] = { kind: "setting", item: knob };
    });
    template.constants.forEach(function (c) {
      if (c.record_path) byRecord[c.record_path] = { kind: "constant", item: c };
    });
    var groups = [
      ["run.json → engine_config, a default amir-batch run", leaves(hidden.engine_config, "engine_config", [])],
      ["run.json → pipeline_options: Docling's options as the engine sets them", leaves(hidden.pipeline_options, "pipeline_options", [])],
      ["Figure-to-data options of each method, at their defaults", leaves(hidden.figure_data, "figure_data", [])]
    ];
    var constants = template.constants.map(function (c) {
      return { path: c.code, value: c.value, constant: c };
    });
    var total = constants.length;
    groups.forEach(function (g) { total += g[1].length; });
    node.appendChild(h("p", null, "What ", h("code", { text: "run.json" }),
      " records under the defaults beyond the settings, and the values in the code that no option sets: " +
      total + " values. A description is shown where the catalogue has one."));
    if (hidden.unordered_paths.length) {
      node.appendChild(h("p", { class: "small muted" }, "Written in any order (compare as sets): ",
        hidden.unordered_paths.map(function (p, i) { return [i ? ", " : "", h("code", { text: p })]; })));
    }
    var search = h("input", { type: "search", id: "defaults-search", placeholder: "path, value or words" });
    var count = h("span", { class: "small muted", "aria-live": "polite" });
    node.appendChild(h("div", { class: "tools" }, h("label", { for: "defaults-search", text: "Search" }), search, count));
    var body = h("tbody");
    var rows = [];
    function describe(path) {
      var found = byRecord[path];
      var field = path.split(".").pop();
      if (!found && path.indexOf("figure_data.") === 0) found = byOption[field];
      if (!found) return null;
      return [h("strong", { text: found.item.title }), ": ", rich(found.item.does),
        found.kind === "setting" && found.item.cli ? [" (", h("code", { text: found.item.cli.flag }), ")"] : ""];
    }
    function addGroup(title, items) {
      var header = h("tr", { class: "group" }, h("th", { colspan: "3", scope: "colgroup", text: title }));
      body.appendChild(header);
      var members = items.map(function (item) {
        var what = item.constant
          ? [h("strong", { text: item.constant.title }), ": ", rich(item.constant.does)]
          : describe(item.path);
        var pathCell = item.constant
          ? h("td", null, link(item.path, (view.code_links[item.path] || [{ url: view.tag_url }])[0].url))
          : h("td", null, h("code", { text: item.path }));
        var row = h("tr", null, pathCell, h("td", { "data-label": "Value" }, h("code", { text: json(item.value) })),
          h("td", null, what || h("span", { class: "muted", text: "—" })));
        var haystack = (item.path + " " + json(item.value) + " " + (row.lastChild.textContent || "")).toLowerCase();
        rows.push({ row: row, header: header, haystack: haystack });
        body.appendChild(row);
        return row;
      });
      return members;
    }
    groups.forEach(function (g) { addGroup(g[0], g[1]); });
    addGroup("Constants in the code (no option sets them)", constants);
    function filter() {
      var words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
      var visible = 0;
      var headers = new Map();
      rows.forEach(function (r) {
        var show = words.every(function (w) { return r.haystack.indexOf(w) >= 0; });
        r.row.hidden = !show;
        if (show) { visible++; headers.set(r.header, true); }
      });
      rows.forEach(function (r) { r.header.hidden = !headers.has(r.header); });
      count.textContent = visible + " of " + rows.length + " shown";
    }
    // Folded: the table is longer than the rest of the page. A search opens it.
    var fold = h("details", { class: "fold" }, h("summary", { text: "The table: " + total + " values" }),
      h("div", { class: "scroll" }, h("table", { class: "defaults" },
        h("thead", null, h("tr", null, ["Path", "Value", "What it does"].map(function (t) {
          return h("th", { scope: "col", text: t });
        }))), body)));
    search.addEventListener("input", function () {
      if (search.value.trim()) fold.open = true;
      filter();
    });
    node.appendChild(fold);
    filter();
    return node;
  }

  // --- release notes -----------------------------------------------------------

  function noteRef(ref, prefix, kind) {
    return h("a", { class: "chip" + (kind ? " " + kind : ""), href: "#/" + ref.version + "/" + ref.id,
      text: prefix + " " + short(ref.version) + ": " + ref.id });
  }

  function notesSection(view) {
    var notes = view.notes;
    var node = section("notes", "What " + view.version + " faced, solved and left unsolved");
    if (!notes) {
      node.appendChild(h("p", { class: "muted", text: "No release notes for this release." }));
      return node;
    }
    node.classList.add("notes");
    node.appendChild(h("p", { class: "small muted", text: "Written: " + notes.written + "." }));
    [["faced", "Faced"], ["solved", "Solved"], ["unsolved", "Left unsolved"]].forEach(function (part) {
      var items = notes[part[0]];
      node.appendChild(h("h3", { text: part[1] + " (" + items.length + ")" }));
      if (!items.length) { node.appendChild(h("p", { class: "muted", text: "None." })); return; }
      node.appendChild(h("ol", null, items.map(function (item) {
        var chips = h("div", { class: "chips" });
        item.steps.forEach(function (key) {
          chips.appendChild(h("span", { class: "chip", text: "step: " + (view.step_titles[key] || key) }));
        });
        item.resolves.forEach(function (ref) { chips.appendChild(noteRef(ref, "resolves", "")); });
        item.resolved_by.forEach(function (ref) { chips.appendChild(noteRef(ref, "resolved in", "good")); });
        if (item.open_since) {
          chips.appendChild(h("a", { class: "chip", href: "#/" + item.open_since + "/" + item.id,
            text: "open since " + short(item.open_since) }));
        }
        if (item.still_open_in && item.still_open_in !== view.version) {
          chips.appendChild(h("a", { class: "chip open", href: "#/" + item.still_open_in + "/" + item.id,
            text: "still open in " + short(item.still_open_in) }));
        } else if (item.still_open_in) {
          chips.appendChild(h("span", { class: "chip open", text: "still open" }));
        }
        var evidence = item.evidence.length ? h("p", { class: "small" }, "Evidence: ",
          item.evidence.map(function (e, i) { return [i ? " · " : "", link(e.label, e.url)]; })) : null;
        return h("li", { class: "note", id: "note-" + view.version + "-" + item.id, tabindex: "-1" },
          h("p", null, rich(item.text)), chips, evidence);
      })));
    });
    if (notes.reconvert) {
      node.appendChild(h("h3", { text: "What to convert again" }));
      node.appendChild(h("p", null, rich(notes.reconvert)));
    }
    return node;
  }

  function changes(view) {
    if (!view.changes) return null;
    var node = section("changes", "Changed since " + view.changes.previous);
    if (!view.changes.lines.length) {
      node.appendChild(h("p", { text: "Nothing that shapes the output." }));
    } else {
      node.appendChild(h("ul", null, view.changes.lines.map(function (line) {
        return h("li", null, h("code", { text: line }));
      })));
    }
    return node;
  }

  function links(view) {
    var node = section("links", "Links");
    node.appendChild(h("ul", { class: "links" }, view.links.map(function (l) {
      return h("li", null, link(l.label, l.url));
    })));
    return node;
  }

  // --- routing -----------------------------------------------------------------

  function route() {
    var parts = window.location.hash.replace(/^#\/?/, "").split("/");
    var version = VIEWS[decodeURIComponent(parts[0] || "")] ? decodeURIComponent(parts[0]) : SITE.latest;
    var item = parts.length > 1 ? decodeURIComponent(parts.slice(1).join("/")) : null;
    if (version !== current) render(version);
    if (item) {
      var target = document.getElementById("note-" + version + "-" + item);
      Array.prototype.forEach.call(document.querySelectorAll(".note.hl"), function (n) { n.classList.remove("hl"); });
      if (target) {
        target.classList.add("hl");
        target.scrollIntoView({ block: "center" });
        target.focus({ preventScroll: true });
      }
    } else if (parts[0]) {
      main.focus({ preventScroll: true });
    }
  }

  function render(version) {
    current = version;
    var view = VIEWS[version];
    var template = view.template ? TEMPLATES[version] : null;
    select.value = version;
    var head = intro(view, template);
    var hasPicker = Boolean(template && view.picker);
    var parts = [about(hasPicker), head.node];
    var picker = null;
    if (hasPicker) {
      picker = makePicker(view, template);
      parts.push(pipeline(view, template, picker), gpu(view, template, picker));
    }
    parts.push(showcase(view, picker));
    if (picker) parts.push(defaults(view, template));
    parts.push(changes(view), notesSection(view), links(view));
    main.replaceChildren.apply(main, parts.filter(Boolean));
    if (picker) picker.update();
    head.fillJumps();
  }

  SITE.versions.forEach(function (view) {
    var headline = view.headline || "";
    if (headline.length > 56) headline = headline.slice(0, 55) + "…";
    select.appendChild(h("option", { value: view.version,
      text: short(view.version) + " · " + view.date + (headline ? " · " + headline : "") }));
  });
  select.addEventListener("change", function () { window.location.hash = "#/" + select.value; });
  window.addEventListener("hashchange", route);
  route();
})();
