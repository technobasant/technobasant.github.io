/* Explainer components: the stepper, the trade-off explorer and the topology.

   Loaded only on pages that hold one (_plugins/explain.rb). Both components ship a
   complete static render, so this file adds to it and the page never depends on
   it. No dependencies, no eval: a formula is a named function in FORMULAS, and a
   data file picks one by name. */
(function () {
  "use strict";

  /* ── Formulas ─────────────────────────────────────────────────────────────
     Each takes the inputs by id and the rows from the data file, and returns one
     result per row. The explorer's Liquid render computes the same thing in the
     same order; scripts/test-explain.mjs checks the two agree. */
  var FORMULAS = {
    /* Break-even rate: the instance's price an hour over the hosted model's price
       for one answer, from unrounded per-million-token prices. Above that many
       answers an hour, the instance costs less. */
    break_even: function (v, rows) {
      return rows.map(function (r) {
        var cost = (v.tokens_in * r.in + v.tokens_out * r.out) / 1e6;
        return { cost: cost, value: v.price / cost };
      });
    },
    /* A month on a warehouse that bills for being awake. One wake is billed for the
       work, the auto-stop wait and the stop; a row is how often it wakes ("once": every
       day, "sessions": the build every day plus the reports in separate sessions on
       working days) or that it never stops ("window" and "always" give the hours).
       A row marked `about` prices whole hours, as the post's "about 30" does. */
    idle_billing: function (v, rows) {
      var wake = (v.autostop * 60 + v.work_s + v.stop_s) / 3600;
      return rows.map(function (r) {
        var h = r.kind === "once" ? v.days * wake
          : r.kind === "sessions" ? (v.days + r.days * v.sessions) * wake
          : r.kind === "window" ? r.days * r.hours : r.hours;
        if (r.about) h = Math.round(h);
        return { hours: h, value: h * v.dbu * v.price };
      });
    }
  };

  var fmt = function (n) { return Math.round(n).toLocaleString("en-US"); };
  /* Four decimals, rounded half up on the decimal value: toFixed(4) alone turns
     0.00475 into 0.0047 because the binary double sits just below it. */
  var money = function (x) { return (Math.round(+(x * 1e4).toPrecision(12)) / 1e4).toFixed(4); };
  /* Cents for a sentence ($1.86, $0.80); the arithmetic keeps the full price. */
  var usd = function (x) { return "$" + (Math.round(+(x * 100).toPrecision(12)) / 100).toFixed(2); };
  var list = function (a) {
    return a.length < 3 ? a.join(" and ") : a.slice(0, -1).join(", ") + ", and " + a[a.length - 1];
  };

  /* Whole dollars, hours to a decimal while they are few, and a length of time. */
  var dollars = function (x) { return "$" + fmt(x); };
  var hours = function (h) { return h < 10 ? h.toFixed(1) : fmt(h); };
  var plural = function (n, w) { return n + " " + w + (n === 1 ? "" : "s"); };
  var span = function (s) {
    var m = Math.floor(s / 60), r = Math.round(s % 60);
    return (m ? plural(m, "minute") : "") + (m && r ? " " : "") + (r || !m ? plural(r, "second") : "");
  };

  /* ── Views ────────────────────────────────────────────────────────────────
     How an explorer reads its formula's rows. `draw` gives each row its detail under
     the label (`sub`), the text of its result (`out`) and whether it is `beaten`, and
     returns the top of the bar scale, the key line, the verdict, and `mark`, where a
     reader's line crosses the bars. A view with `mark` draws that line, one with
     `legend` draws the swatches; `solid` bars carry no state. */
  var VIEWS = {
    break_even: {
      mark: true,
      legend: [["xp__sw xp__sw--on", "Instance cheaper"], ["xp__sw", "API cheaper"]],
      draw: function (v, res, cfg) {
        var top = v.rate, less = [], more = [];
        res.forEach(function (x, i) {
          x.beaten = v.rate > x.value;
          x.out = fmt(x.value);
          x.sub = "$" + money(x.cost) + " an answer";
          top = Math.max(top, x.value);
          (x.beaten ? less : more).push.apply(x.beaten ? less : more, cfg.rows[i].names);
        });
        return {
          top: top,
          mark: v.rate,
          key: "Your rate: " + fmt(v.rate) + " " + cfg.unit,
          verdict: "At " + fmt(v.rate) + " " + cfg.unit + ", an instance at " + usd(v.price) + " an hour costs " +
            (less.length ? "less than " + list(less) : "") + (less.length && more.length ? ", but " : "") +
            (more.length ? "more than " + list(more) : "") + "."
        };
      }
    },
    idle_billing: {
      solid: true,
      draw: function (v, res, cfg) {
        var top = 0, kind = {}, billed = v.autostop * 60 + v.work_s + v.stop_s;
        res.forEach(function (x, i) {
          var about = cfg.rows[i].about ? "about " : "";
          kind[cfg.rows[i].kind] = x;
          x.out = about + dollars(x.value);
          x.sub = about + hours(x.hours) + " hours awake";
          top = Math.max(top, x.value);
        });
        return {
          top: top,
          key: usd(v.dbu * v.price) + " an hour awake: " + v.dbu + " DBU at " + usd(v.price),
          verdict: "At a " + v.autostop + "-minute auto-stop, each wake is billed for " + span(billed) + ", " +
            Math.round((v.autostop * 60 + v.stop_s) * 100 / billed) + "% of it the wait to stop. The warehouse costs " +
            dollars(kind.once.value) + " a month woken once a day and " + dollars(kind.window.value) + " awake through working hours."
        };
      }
    }
  };

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }

  /* ── Stepper ──────────────────────────────────────────────────────────────
     Reads the static render: the scenarios and their steps are the ordered lists
     already on the page, each step carrying its active nodes, node states and
     counter values as data attributes. */
  function stepper(root) {
    var topo = root.querySelector(".xp__topo");
    var nodes = {};
    topo.querySelectorAll(".xp__node").forEach(function (n) { nodes[n.dataset.node] = n; });
    var edges = [].slice.call(topo.querySelectorAll(".xp__edge"));
    var defs = JSON.parse(root.querySelector(".xp__counters").textContent);
    var scenarios = [].map.call(root.querySelectorAll(".xp__sc"), function (sc) {
      return {
        label: sc.dataset.label,
        short: sc.dataset.short || "",
        setting: sc.dataset.setting || "",
        steps: [].map.call(sc.querySelectorAll(".xp__steps > li"), function (li) {
          return {
            cap: li.querySelector(".xp__cap").textContent,
            active: li.dataset.active.split(" "),
            nodes: JSON.parse(li.dataset.nodes) || {},
            ctr: JSON.parse(li.dataset.counters) || {}
          };
        })
      };
    });
    var cur = 0, step = 0, id = root.id;

    var tabs = el("div", { "class": "xp__tabs", role: "tablist", "aria-label": "Scenario" });
    var tabEls = scenarios.map(function (s, i) {
      var t = el("button", { type: "button", "class": "xp__tab", role: "tab", id: id + "-tab" + i, "aria-controls": id + "-panel" });
      /* A very narrow panel swaps in the short label by CSS; the hidden one is out
         of the accessible name, so the name is always the text that is showing. */
      if (s.short) t.append(el("span", { "class": "xp__t-full" }, s.label), el("span", { "class": "xp__t-short" }, s.short));
      else t.textContent = s.label;
      t.addEventListener("click", function () { pick(i); });
      tabs.appendChild(t);
      return t;
    });
    tabs.addEventListener("keydown", function (e) {
      var n = scenarios.length, to = { ArrowRight: cur + 1, ArrowDown: cur + 1, ArrowLeft: cur - 1, ArrowUp: cur - 1, Home: 0, End: n - 1 }[e.key];
      if (to == null) return;
      e.preventDefault();
      pick((to + n) % n);
      tabEls[cur].focus();
    });

    var setting = el("p", { "class": "xp__setting" });
    var back = el("button", { type: "button", "class": "xp__btn" }, "Back");
    var next = el("button", { type: "button", "class": "xp__btn" }, "Next");
    var pos = el("span", { "class": "xp__pos" });
    var nav = el("div", { "class": "xp__nav" });
    nav.append(back, pos, next);
    var live = el("p", { "class": "xp__live", "aria-live": "polite", "aria-atomic": "true" });
    var probe = el("p", { "class": "xp__live xp__probe", "aria-hidden": "true" });
    var ctr = el("dl", { "class": "xp__ctr" });
    var cells = [];
    var dds = defs.map(function (d) {
      var dd = el("dd");
      var div = el("div");
      div.append(el("dt", {}, d.label), dd);
      ctr.appendChild(div);
      cells.push(div);
      return dd;
    });
    var panel = el("div", { "class": "xp__ui", role: "tabpanel", id: id + "-panel" });
    panel.append(nav, live, probe, ctr);

    function go(d) {
      var to = step + d;
      if (to < 0 || to >= scenarios[cur].steps.length) return;
      step = to;
      show();
    }
    back.addEventListener("click", function () { go(-1); });
    next.addEventListener("click", function () { go(1); });

    function pick(i) {
      cur = i;
      step = 0;
      tabEls.forEach(function (t, j) {
        t.setAttribute("aria-selected", j === i);
        t.tabIndex = j === i ? 0 : -1;
      });
      panel.setAttribute("aria-labelledby", id + "-tab" + i);
      setting.textContent = scenarios[i].setting;
      setting.hidden = !scenarios[i].setting;
      show();
    }

    function show() {
      var sc = scenarios[cur], st = sc.steps[step];
      for (var nid in nodes) {
        var n = nodes[nid], ns = st.nodes[nid] || {};
        n.classList.toggle("is-on", st.active.indexOf(nid) > -1);
        if (ns.state) n.dataset.state = ns.state; else delete n.dataset.state;
        n.querySelector(".xp__state").textContent = ns.text || "";
      }
      edges.forEach(function (e) {
        e.classList.toggle("is-on", st.active.indexOf(e.dataset.from) > -1 && st.active.indexOf(e.dataset.to) > -1);
      });
      live.textContent = st.cap;
      pos.textContent = "Step " + (step + 1) + " of " + sc.steps.length;
      back.setAttribute("aria-disabled", step === 0);
      next.setAttribute("aria-disabled", step === sc.steps.length - 1);
      /* A value stays once a step has set it. Only counters that have one are shown,
         in a two-column grid; an odd one out takes the full row, so no counter sits
         alone beside an empty cell. */
      var shown = [];
      defs.forEach(function (d, i) {
        var v = null;
        for (var s = 0; s <= step; s++) if (sc.steps[s].ctr[d.id]) v = sc.steps[s].ctr[d.id];
        dds[i].textContent = v || "";
        cells[i].hidden = !v;
        cells[i].classList.remove("is-wide");
        if (v) shown.push(cells[i]);
      });
      ctr.hidden = !shown.length;
      if (shown.length % 2) shown[shown.length - 1].classList.add("is-wide");
    }

    /* Reserve the tallest caption's height so Next never moves the controls; on a
       narrow screen the captions are short enough that the gap would only be blank. */
    function fit() {
      var h = 0;
      live.style.minHeight = "";
      if (matchMedia("(max-width: 48rem)").matches) return;
      scenarios.forEach(function (s) {
        s.steps.forEach(function (t) {
          probe.textContent = t.cap;
          h = Math.max(h, probe.offsetHeight);
        });
      });
      live.style.minHeight = h + "px";
    }

    topo.before(tabs, setting);
    topo.after(panel);
    root.classList.add("xp--live");
    pick(0);
    fit();
    var raf;
    addEventListener("resize", function () { cancelAnimationFrame(raf); raf = requestAnimationFrame(fit); });
    if (document.fonts) document.fonts.ready.then(fit);
  }

  /* ── Explorer ─────────────────────────────────────────────────────────────
     Inputs are a range and a number field kept in sync; the range only snaps the
     displayed value, so a typed or preset value (0.8048) stays exact. */
  function explorer(root) {
    var cfg = JSON.parse(root.dataset.config), calc = FORMULAS[cfg.formula], view = VIEWS[cfg.formula], id = root.id;
    var vals = {}, fields = el("div", { "class": "xp__fields" }), more = el("div", { "class": "xp__fields" }), ctl = {};
    cfg.inputs.forEach(function (i) { vals[i.id] = i.default; });

    function put(i, v) {
      v = Math.min(i.max, Math.max(i.min, v));
      vals[i.id] = v;
      ctl[i.id].range.value = v;
      render();
    }

    cfg.inputs.forEach(function (i) {
      var f = el("div", { "class": "xp__field" }), nid = id + "-" + i.id;
      var range = el("input", { type: "range", "class": "xp__range", min: i.min, max: i.max, step: i.step, value: i.default, "aria-labelledby": nid + "-l" });
      var num = el("input", { type: "number", "class": "xp__num", id: nid, min: i.min, max: i.max, step: "any", value: i.default, "aria-describedby": (i.prefix ? nid + "-p " : "") + nid + "-u" });
      var pair = el("div", { "class": "xp__pair" });
      /* A prefix (the $ of a price) sits inside the field, so the value is the plain
         number and the unit still reads after it. */
      var field = num;
      if (i.prefix) {
        field = el("span", { "class": "xp__adorn" });
        field.append(el("span", { "class": "xp__pre", id: nid + "-p" }, i.prefix), num);
      }
      pair.append(field, el("span", { "class": "xp__unit", id: nid + "-u" }, i.unit), range);
      f.append(el("label", { id: nid + "-l", "for": nid }, i.label), pair);
      range.addEventListener("input", function () { num.value = range.value; put(i, +range.value); });
      num.addEventListener("input", function () { if (num.value !== "" && isFinite(+num.value)) put(i, +num.value); });
      num.addEventListener("change", function () { num.value = vals[i.id]; });
      var pb = [];
      if (i.presets) {
        var box = el("div", { "class": "xp__presets", role: "group", "aria-label": i.label + " presets" });
        i.presets.forEach(function (p) {
          var b = el("button", { type: "button", "class": "xp__btn" }, p.label);
          b.addEventListener("click", function () { num.value = p.value; put(i, p.value); });
          pb.push([b, p.value]);
          box.appendChild(b);
        });
        f.appendChild(box);
      }
      ctl[i.id] = { range: range, num: num, presets: pb };
      (i.advanced ? more : fields).appendChild(f);
    });
    /* Inputs flagged `advanced` sit in a closed disclosure, below the two a reader
       is likely to change. */
    var details = null;
    if (more.children.length) {
      details = el("details", { "class": "xp__more" });
      details.append(el("summary", {}, cfg.more_label || "More assumptions"), more);
    }

    var out = el("div", { "class": "xp__out" });
    var key = el("p", { "class": "xp__key" });
    var keyText = el("span");
    var keyBox = el("span");
    if (view.mark) keyBox.append(el("i", { "class": "xp__keymark" }));
    keyBox.append(keyText);
    key.appendChild(keyBox);
    if (view.legend) {
      var legend = el("span", { "class": "xp__legend" });
      view.legend.forEach(function (l) {
        var item = el("span");
        item.append(el("i", { "class": l[0], "aria-hidden": "true" }), l[1]);
        legend.appendChild(item);
      });
      key.appendChild(legend);
    }
    if (view.solid) root.classList.add("xp--solid");
    var rows = cfg.rows.map(function (r) {
      var row = el("div", { "class": "xp__row" }), lab = el("span", { "class": "xp__rl" });
      var cost = el("span", { "class": "xp__unit" });
      var fill = el("i", { "class": "xp__fill" }), mark = el("b", { "class": "xp__mark" });
      var track = el("span", { "class": "xp__track" });
      var o = el("output", { "class": "xp__ro", "aria-live": "off" });
      /* A hyphenated name stays whole on one line ("GPT-6.1 Sol" must not break at
         the hyphen). */
      r.label.split(" ").forEach(function (w, k) {
        if (k) lab.append(" ");
        if (w.indexOf("-") > -1) lab.append(el("span", { "class": "xp__nb" }, w)); else lab.append(w);
      });
      lab.append(el("br"), cost);
      track.appendChild(fill);
      if (view.mark) track.appendChild(mark);
      row.append(lab, track, o);
      return { row: row, cost: cost, fill: fill, mark: mark, o: o };
    });
    var verdict = el("output", { "class": "xp__verdict", "for": Object.keys(ctl).map(function (k) { return id + "-" + k; }).join(" ") });
    out.appendChild(key);
    rows.forEach(function (r) { out.appendChild(r.row); });
    out.appendChild(verdict);

    function render() {
      var res = calc(vals, cfg.rows), d = view.draw(vals, res, cfg), top = d.top || 1;
      res.forEach(function (x, i) {
        var r = rows[i];
        r.fill.style.width = (x.value / top * 100) + "%";
        if (view.mark) r.mark.style.left = (d.mark / top * 100) + "%";
        r.o.value = x.out;
        r.cost.textContent = x.sub;
        r.row.classList.toggle("is-beaten", !!x.beaten);
      });
      keyText.textContent = d.key;
      verdict.value = d.verdict;
      cfg.inputs.forEach(function (i) {
        ctl[i.id].presets.forEach(function (p) { p[0].setAttribute("aria-pressed", vals[i.id] === p[1]); });
      });
    }

    /* The result first, then the controls that change it. */
    if (details) fields.appendChild(details);
    root.querySelector(".xp__title").after(out, fields);
    root.classList.add("xp--live");
    render();
  }

  /* ── Topology ─────────────────────────────────────────────────────────────
     Reads the static render: each part is a box, and its detail is one entry of the
     plain list under the diagram. The boxes become buttons (one is chosen at a time),
     the list is hidden, and the chosen part's entry is shown in a panel in its place. */
  function topology(root) {
    var items = {}, btns = [];
    root.querySelectorAll(".xp__item").forEach(function (i) { items[i.dataset.node] = i; });
    var panel = el("div", { "class": "xp__panel", id: root.id + "-panel", "aria-live": "polite" });
    var probe = el("div", { "class": "xp__panel xp__probe", "aria-hidden": "true" });
    var ui = el("div", { "class": "xp__ui" });
    ui.append(panel, probe);

    /* A part's entry, under the name of its lane, into the panel (or the probe). */
    function fill(box, b) {
      var lane = b.closest(".xp__lane"), dl = el("dl");
      box.textContent = "";
      if (lane) box.appendChild(el("p", { "class": "xp__d-lane" }, lane.querySelector(".xp__lane-l").textContent));
      dl.appendChild(items[b.dataset.node].cloneNode(true));
      box.appendChild(dl);
    }

    function pick(b, scroll) {
      btns.forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
      fill(panel, b);
      /* On a phone the panel is far below the part that was pressed. */
      var r = panel.getBoundingClientRect();
      if (scroll && (r.top < 0 || r.bottom > innerHeight)) {
        panel.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
      }
    }

    root.querySelectorAll(".xp__node").forEach(function (d) {
      var b = el("button", { type: "button", "class": d.className, "data-node": d.dataset.node, "aria-pressed": "false", "aria-controls": panel.id });
      while (d.firstChild) b.appendChild(d.firstChild);
      d.replaceWith(b);
      b.addEventListener("click", function () { pick(b, true); });
      btns.push(b);
    });

    /* Reserve the tallest entry's height above the phone breakpoint, where the panel
       sits right under the diagram and a shorter entry would only leave a gap. */
    function fit() {
      var h = 0;
      panel.style.minHeight = "";
      if (matchMedia("(max-width: 48rem)").matches) return;
      btns.forEach(function (b) { fill(probe, b); h = Math.max(h, probe.offsetHeight); });
      panel.style.minHeight = h + "px";
    }

    root.querySelector(".xp__title").after(el("p", { "class": "xp__hint" }, "Select a part for its role, its figure and its decision."));
    root.querySelector(".xp__static").before(ui);
    root.classList.add("xp--live");
    pick(btns[0]);
    fit();
    var raf;
    addEventListener("resize", function () { cancelAnimationFrame(raf); raf = requestAnimationFrame(fit); });
    if (document.fonts) document.fonts.ready.then(fit);
  }

  if (typeof document !== "undefined") {
    var run = function () {
      document.querySelectorAll(".xp--stepper").forEach(stepper);
      document.querySelectorAll(".xp--explorer").forEach(explorer);
      document.querySelectorAll(".xp--topology").forEach(topology);
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
  }
  if (typeof module !== "undefined") module.exports = { FORMULAS: FORMULAS, VIEWS: VIEWS, fmt: fmt, money: money, usd: usd, list: list };
})();
