// Dashboard charts. Colours follow the M3 tokens in theme.css; text uses ink tokens,
// never series colours. Chart.js is vendored (no network access needed).
(function () {
  "use strict";
  var el = document.getElementById("chart-data");
  if (!el || typeof Chart === "undefined") { return; }
  var data = JSON.parse(el.textContent);

  var css = getComputedStyle(document.documentElement);
  function token(name, fallback) { return (css.getPropertyValue(name) || "").trim() || fallback; }
  var INK = token("--m3-on-surface", "#1A1B20");
  var INK2 = token("--m3-on-surface-variant", "#45464F");
  var GRID = token("--m3-surface-container", "#EEEDF2");
  var AXIS = token("--m3-outline", "#C5C6D0");
  var SURFACE = "#FFFFFF"; // card surface, used for the 2px gap between marks
  var PRIMARY = token("--m3-primary", "#3559A8");
  var TERTIARY = token("--m3-tertiary", "#705574");

  // Funnel: one hue, dark to light by stage (sequential for magnitude).
  var FUNNEL = [PRIMARY, "#4E72C2", "#7D9BE0", "#AEC6FF", "#D9E2FF"];
  // Status ring: fixed hue per category (never by rank). Checked with validate_palette.js; the
  // neutral grey for withdrawn is intentional, and every segment is named in the legend with its count.
  var BREAKDOWN_COLOURS = {
    in_progress: PRIMARY, interviewing: "#C2711A", accepted: token("--m3-success", "#2E7D4F"),
    rejected: token("--m3-error", "#BA1A1A"), withdrawn: "#7A7C86", ghosted: "#A8870F"
  };

  Chart.defaults.font.family = 'Roboto, "Segoe UI", sans-serif';
  Chart.defaults.font.size = 11;
  Chart.defaults.color = INK2;
  Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.plugins.tooltip.padding = 10;

  function empty(id) {
    var canvas = document.getElementById(id);
    canvas.parentNode.classList.add("d-none");
    var msg = document.querySelector('[data-empty-for="' + id + '"]');
    if (msg) { msg.classList.remove("d-none"); }
  }
  function sum(rows, key) { return rows.reduce(function (t, r) { return t + (r[key] || 0); }, 0); }
  function ctx(id) { return document.getElementById(id).getContext("2d"); }

  var gridStyle = { color: GRID };
  var axisLine = { color: AXIS };

  // Weekly: bars = applied, line = responses (same scale, one axis).
  var weekly = data.weekly || [];
  if (sum(weekly, "applied") + sum(weekly, "responses") === 0) {
    empty("chart-weekly");
  } else {
    var labels = weekly.map(function (w, i) {
      if (i === weekly.length - 1) { return "This wk"; }
      var d = new Date(w.week_start + "T00:00:00");
      return d.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
    });
    new Chart(ctx("chart-weekly"), {
      data: {
        labels: labels,
        datasets: [
          { type: "bar", label: "Applied", data: weekly.map(function (w) { return w.applied; }),
            backgroundColor: PRIMARY, borderRadius: { topLeft: 4, topRight: 4 }, borderSkipped: "bottom",
            maxBarThickness: 40, order: 2 },
          { type: "line", label: "Responses received", data: weekly.map(function (w) { return w.responses; }),
            borderColor: TERTIARY, backgroundColor: TERTIARY, borderWidth: 2, tension: 0.25,
            pointRadius: 4, pointBackgroundColor: TERTIARY, pointBorderColor: SURFACE, pointBorderWidth: 2,
            order: 1 }
        ]
      },
      options: {
        interaction: { mode: "index", intersect: false },
        scales: {
          x: { grid: { display: false }, border: axisLine, ticks: { color: INK2 } },
          y: { beginAtZero: true, ticks: { precision: 0, color: INK2 }, grid: gridStyle, border: { display: false } }
        },
        plugins: { legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 8, color: INK2 } } }
      }
    });
  }

  // Funnel: horizontal bars, one hue stepped by stage.
  var funnel = data.funnel || [];
  if (sum(funnel, "count") === 0) {
    empty("chart-funnel");
  } else {
    new Chart(ctx("chart-funnel"), {
      type: "bar",
      data: {
        labels: funnel.map(function (f) { return f.label; }),
        datasets: [{
          data: funnel.map(function (f) { return f.count; }),
          backgroundColor: FUNNEL, borderRadius: { topRight: 4, bottomRight: 4 }, borderSkipped: "left",
          barPercentage: 0.8, categoryPercentage: 0.9
        }]
      },
      options: {
        indexAxis: "y",
        scales: {
          x: { beginAtZero: true, ticks: { precision: 0, color: INK2 }, grid: gridStyle, border: { display: false } },
          y: { grid: { display: false }, border: axisLine, ticks: { color: INK } }
        },
        plugins: { legend: { display: false } }
      }
    });
  }

  // Callback rate by source: single series, rate in percent; null rates are skipped.
  var callback = (data.callback || []).filter(function (r) { return r.rate !== null; });
  if (!callback.length) {
    empty("chart-callback");
  } else {
    new Chart(ctx("chart-callback"), {
      type: "bar",
      data: {
        labels: callback.map(function (r) { return r.label; }),
        datasets: [{
          data: callback.map(function (r) { return Math.round(r.rate); }),
          backgroundColor: PRIMARY, borderRadius: { topRight: 4, bottomRight: 4 }, borderSkipped: "left",
          barPercentage: 0.7
        }]
      },
      options: {
        indexAxis: "y",
        scales: {
          x: { beginAtZero: true, max: 100, ticks: { color: INK2, callback: function (v) { return v + "%"; } },
               grid: gridStyle, border: { display: false } },
          y: { grid: { display: false }, border: axisLine, ticks: { color: INK } }
        },
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { label: function (c) {
            return c.parsed.x + "% of " + callback[c.dataIndex].applied + " applied";
          } } }
        }
      }
    });
  }

  // Breakdown ring with a legend that names every segment and its count.
  var breakdown = data.breakdown || [];
  var total = sum(breakdown, "count");
  if (total === 0) {
    empty("chart-breakdown");
  } else {
    var shown = breakdown.filter(function (b) { return b.count > 0; });
    new Chart(ctx("chart-breakdown"), {
      type: "doughnut",
      data: {
        labels: shown.map(function (b) { return b.label; }),
        datasets: [{
          data: shown.map(function (b) { return b.count; }),
          backgroundColor: shown.map(function (b) { return BREAKDOWN_COLOURS[b.key]; }),
          borderColor: SURFACE, borderWidth: 2, hoverOffset: 4
        }]
      },
      options: { cutout: "62%", plugins: { legend: { display: false } } },
      plugins: [{
        id: "centreTotal",
        afterDraw: function (chart) {
          var a = chart.chartArea, c = chart.ctx;
          c.save();
          c.textAlign = "center"; c.textBaseline = "middle"; c.fillStyle = INK;
          c.font = '500 22px Roboto, "Segoe UI", sans-serif';
          c.fillText(String(total), (a.left + a.right) / 2, (a.top + a.bottom) / 2);
          c.restore();
        }
      }]
    });
    var legend = document.getElementById("breakdown-legend");
    shown.forEach(function (b) {
      var li = document.createElement("li");
      var sw = document.createElement("i");
      sw.style.background = BREAKDOWN_COLOURS[b.key];
      li.appendChild(sw);
      li.appendChild(document.createTextNode(b.label + " " + b.count));
      legend.appendChild(li);
    });
  }
})();
