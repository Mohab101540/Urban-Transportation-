// The web dashboard. data.js holds sums and the numbers to divide by, so every average here is
// calculated again after the filters. python/build_web_dashboard.py explains the rules.
"use strict";

const D = window.DATA, $ = (id) => document.getElementById(id);
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const CLASSES = { Weekday: [0, 1, 2, 3, 4], Weekend: [5, 6], Holiday: [7], "All days": [0, 1, 2, 3, 4, 5, 6, 7] };
const PERIODS = { Night: [0, 5], Early: [5, 7], "AM peak": [7, 9], Midday: [9, 14], "PM peak": [14, 19], Evening: [19, 24] };
const TYPES = ["Local", "Limited", "SBS", "Express"], BOROUGHS = D.boroughs.slice(0, 6);
const HOURS = Array.from({ length: 24 }, (_, h) => `${String(h).padStart(2, "0")}:00`);
const REPO = "https://github.com/Mohab101540/Urban-Transportation-/blob/main/";
const START = { from: 0, to: 11, mode: "All", type: "All", borough: "All", day: "Weekday" };

const load = (key, otherwise) => { try { return JSON.parse(localStorage.getItem(`uta-${key}`)) ?? otherwise; } catch { return otherwise; } };
const store = (key, value) => { try { localStorage.setItem(`uta-${key}`, JSON.stringify(value)); } catch { /* private window: settings last until the page closes */ } };
const state = { ...START }, chosen = {}, choice = { drill: null, load: "Fullest", rank: 10 };
let charts = [], cards = {};

const sum = (list) => list.reduce((a, b) => a + b, 0);
const esc = (text) => String(text ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const count = (n) => n == null ? "no data" : Math.round(n).toLocaleString("en-GB");
const short = (n) => n >= 1e6 ? `${(n / 1e6).toFixed(2)}M` : n >= 1e4 ? `${Math.round(n / 1e3)}K` : count(n);
const round = (n, digits = 1) => n == null || !isFinite(n) ? null : +n.toFixed(digits);
const colour = (name) => getComputedStyle(document.documentElement).getPropertyValue(`--${name}`).trim();
const objects = ({ columns, rows }) => rows.map((row) => Object.fromEntries(columns.map((c, i) => [c, row[i]])));
const months = () => MONTHS.map((_, m) => m).filter((m) => m >= state.from && m <= state.to);
const modes = () => ["Bus", "Subway"].filter((m) => state.mode === "All" || state.mode === m);
const modeColour = (mode) => colour(mode === "Bus" ? "bus" : "subway");

const SEGMENTS = objects(D.segments), LOAD = objects(D.load), PATTERNS = objects(D.patterns), Q9 = objects(D.q9);
const SCATTER = objects(D.tables.q6_1_busy_and_slow_routes), UNUSUAL = objects(D.tables.bus_unusual_days);
// The capacity data places these six routes in Staten Island, as dashboard 3 in Tableau does.
LOAD.forEach((row) => { if (row.borough === "Other") row.borough = "Staten Island"; });

// ---------- Calculations ----------
const inBorough = (row) => state.borough === "All" || row.borough === state.borough;
const groups = (mode) => D.demand.filter((g) => g.mode === mode && inBorough(g) && (mode === "Subway" || state.type === "All" || g.type === state.type));
const dayCount = (ms = months(), classes = CLASSES[state.day], hour = 12) => sum(ms.map((m) => sum(classes.map((c) => D.days[m][c][hour]))));

function byHour(mode, classes = CLASSES[state.day], ms = months()) {
  const chosenGroups = groups(mode);
  return HOURS.map((_, h) => {
    const days = dayCount(ms, classes, h);
    return days && chosenGroups.length ? sum(chosenGroups.map((g) => sum(ms.map((m) => sum(classes.map((c) => g.hourly[m][c][h])))))) / days : null;
  });
}
function perDay(mode, ms = months(), classes = CLASSES[state.day], from = groups(mode)) {
  const days = dayCount(ms, classes);
  return days && from.length ? sum(from.map((g) => sum(ms.map((m) => sum(classes.map((c) => sum(g.hourly[m][c]))))))) / days : null;
}
const speedRows = () => D.speeds.filter((s) => inBorough(s) && (state.type === "All" ? s.type !== "Express" : s.type === state.type));
function mph(rows, hours, ms = months()) {
  const add = (field) => sum(rows.map((r) => sum(ms.map((m) => sum(hours.map((h) => r[field][m][h]))))));
  const minutes = add("minutes");
  return minutes ? add("miles") / (minutes / 60) : null;
}
const range = ([from, to]) => Array.from({ length: to - from }, (_, i) => from + i);
const segments = () => SEGMENTS.filter((s) => inBorough(s) && (state.type === "All" || s.route_type === state.type));
const lost = (rows, peak = "") => {
  const [now, base] = peak ? [`${peak}_minutes`, `${peak}_baseline_minutes`] : ["peak_minutes", "baseline_minutes"];
  const used = rows.filter((r) => r[now] != null);
  return used.length ? { percent: 100 * (1 - sum(used.map((r) => r[base])) / sum(used.map((r) => r[now]))), hours: sum(used.map((r) => r[now] - r[base])) / 60 } : { percent: null, hours: null };
};
const loadRows = () => LOAD.filter((r) => inBorough(r) && (state.day === "All days" || r.day_type === state.day));
const loadOf = (rows) => { const trips = sum(rows.map((r) => r.trips_measured)); return trips ? 100 * sum(rows.map((r) => r.load_times_trips)) / trips : null; };
const places = (kind) => D.places.filter((p) => p.kind === kind && p.riders && inBorough(p) && (kind === "Station" || state.type === "All" || p.type === state.type));
const placeDays = { Weekday: [0], Weekend: [1], Holiday: [2], "All days": [0, 1, 2] };
const placeRiders = (p, ms = months()) => sum(ms.map((m) => sum(placeDays[state.day].map((d) => p.riders[m][d]))));

// ---------- Chart parts ----------
function base(extra) {
  const ink = colour("ink"), muted = colour("muted"), line = colour("line");
  const axis = (a) => a && [a].flat().map((one) => ({ axisLine: { lineStyle: { color: line } }, axisTick: { show: false }, nameTextStyle: { color: muted }, ...one,
    axisLabel: { color: muted, fontSize: 12, hideOverlap: true, ...one.axisLabel }, splitLine: { show: one.type === "value", lineStyle: { color: line }, ...one.splitLine } }));
  return { animationDuration: 250, textStyle: { fontFamily: '"Segoe UI", Calibri, Arial, sans-serif', color: ink }, grid: { left: 8, right: 18, top: 34, bottom: 8, containLabel: true },
    aria: { enabled: true }, ...extra, legend: { top: 0, textStyle: { color: ink }, type: "scroll", ...extra.legend }, xAxis: axis(extra.xAxis), yAxis: axis(extra.yAxis),
    tooltip: { trigger: "axis", backgroundColor: colour("card"), borderColor: line, textStyle: { color: ink }, confine: true, ...extra.tooltip } };
}
// Lines, areas or bars for the same series: [{name, data, color}]
function plot(kind, labels, series, { unit = "", format = count, zero = true, name = "" } = {}) {
  const bars = kind === "bar" || kind === "row";
  const label = { type: "category", data: labels, boundaryGap: bars, inverse: kind === "row", axisLabel: bars && kind !== "row" && labels.length < 9 ? { interval: 0, width: 74, overflow: "break" } : {} };
  const value = { type: "value", scale: !zero && !bars, name: kind === "row" ? "" : name, nameTextStyle: { align: "left" }, axisLabel: { formatter: (n) => format === count ? short(n) : `${n}` } };
  return base({ grid: { left: 8, right: kind === "row" ? 52 : 18, top: 34, bottom: 8, containLabel: true }, xAxis: kind === "row" ? value : label, yAxis: kind === "row" ? label : value, legend: series.length > 1 ? undefined : { show: false },
    tooltip: { axisPointer: { type: bars ? "shadow" : "line" }, valueFormatter: (n) => n == null ? "no data" : format(n) + unit },
    series: series.map((s) => ({ name: s.name, data: s.data, type: bars ? "bar" : "line", itemStyle: { color: s.color, borderRadius: kind === "row" ? [0, 4, 4, 0] : bars ? [4, 4, 0, 0] : 0 },
      lineStyle: { width: 2, color: s.color, type: s.dash ? "dashed" : "solid" }, areaStyle: kind === "area" ? { opacity: .18 } : undefined, symbol: "circle", symbolSize: 7, showSymbol: labels.length < 14, barMaxWidth: 26,
      label: { show: kind === "row" && series.length < 3, position: "right", color: colour("ink"), formatter: (p) => p.value == null ? "" : (format === count ? short(p.value) : format(p.value)) + unit } })) });
}
function heat(xs, ys, cells, { low = "low", high = "bus", unit = "", max, labels = false, format = count, empty = "" } = {}) {
  const values = cells.map((c) => c[2]).filter((v) => v != null);
  return base({ grid: { left: 4, right: 8, top: 26, bottom: 4, containLabel: true }, legend: { show: false }, xAxis: { type: "category", data: xs, position: "top", splitLine: { show: false } }, yAxis: { type: "category", data: ys, inverse: true },
    visualMap: { show: false, min: max ? 0 : Math.min(...values), max: max ?? Math.max(...values), inRange: { color: [colour(low), colour(high)] } },
    tooltip: { trigger: "item", formatter: (p) => `${esc(ys[p.value[1]])}, ${esc(xs[p.value[0]])}<br><b>${p.value[2] == null ? empty : format(p.value[2]) + unit}</b>` },
    series: [{ type: "heatmap", data: cells.map((c) => ({ value: [c[0], c[1], c[2] ?? "-"] })), label: { show: labels, color: colour("ink"), fontSize: 11 }, itemStyle: { borderColor: colour("card"), borderWidth: 1 }, emphasis: { itemStyle: { borderColor: colour("ink"), borderWidth: 2 } } }] });
}
// A map without background tiles, so that it works offline. One degree of longitude is shorter
// than one of latitude at 40.7 north, so the plot is as wide as it is high.
function map(series, tooltip, box, legend) {
  const side = Math.min(box.clientWidth, box.clientHeight - 30), left = (box.clientWidth - side) / 2;
  const names = { Manhattan: [-74.045, 40.79], Brooklyn: [-73.97, 40.552], Queens: [-73.735, 40.82], Bronx: [-73.79, 40.885], "Staten Island": [-74.17, 40.5] };
  const zoom = { type: "inside", filterMode: "none" };
  return base({ grid: { left, width: side, top: 30, height: side, containLabel: false }, legend: legend ? undefined : { show: false }, tooltip: { trigger: "item", formatter: tooltip },
    xAxis: { type: "value", min: -74.265, max: -73.695, show: false }, yAxis: { type: "value", min: 40.485, max: 40.917, show: false }, dataZoom: [{ ...zoom, xAxisIndex: 0 }, { ...zoom, yAxisIndex: 0 }],
    series: [...series, { type: "scatter", silent: true, symbolSize: 0, data: Object.entries(names).map(([name, value]) => ({ name, value })), label: { show: true, formatter: "{b}", color: colour("muted"), fontSize: 13, fontWeight: 600 }, z: 1 }] });
}

// ---------- Cards ----------
// uses: the filters a chart follows. types: the chart types a reader can choose from.
const NAMES = { months: "months", mode: "mode", type: "bus route type", borough: "borough", day: "day type" };
const TYPE_NAMES = { line: "Line", area: "Area", bar: "Bars", row: "Bars", heat: "Heatmap", map: "Map", scatter: "Scatter", table: "Table", index: "Index lines" };
const card = (id, title, sub, uses, types, draw, table, more = {}) => ({ id, title, sub, uses, types: [...types, "table"], draw, table, ...more });

function cardHtml(c) {
  const type = chosen[c.id] ?? c.types[0];
  const uses = c.uses.length ? `Follows: ${c.uses.map((u) => NAMES[u]).join(", ")}.` : "Does not follow the filters.";
  return `<section class="card ${c.size ?? ""}" aria-labelledby="t-${c.id}"><div class="top"><h2 id="t-${c.id}">${c.title}</h2><div class="tools">${c.control ?? ""}
    <select data-type="${c.id}" aria-label="Chart type of: ${c.title}">${c.types.map((t) => `<option value="${t}" ${t === type ? "selected" : ""}>${TYPE_NAMES[t]}</option>`).join("")}</select>
    <select data-save="${c.id}" aria-label="Export: ${c.title}"><option value="">Export</option><option value="csv">CSV</option><option value="xlsx">Excel</option></select></div></div>
    <p class="sub">${typeof c.sub === "function" ? c.sub() : c.sub}</p><div class="chart ${c.height ?? ""}" id="c-${c.id}"></div><p class="uses">${uses}${c.note ? ` ${c.note}` : ""}</p></section>`;
}
function tableHtml({ columns, rows }, sortable) {
  const numeric = columns.map((_, i) => rows.some((r) => typeof r[i] === "number") && rows.every((r) => r[i] == null || typeof r[i] === "number"));
  const show = (v) => v == null ? "" : typeof v === "number" ? v.toLocaleString("en-GB", { maximumFractionDigits: 3 }) : esc(v);
  return `<table><thead><tr>${columns.map((c, i) => `<th scope="col" class="${numeric[i] ? "number" : ""}" ${sortable?.column === i ? `aria-sort="${sortable.down ? "descending" : "ascending"}"` : ""}>${sortable ? `<button type="button" data-sort="${i}">${esc(c)}${sortable.column === i ? (sortable.down ? " ▼" : " ▲") : ""}</button>` : esc(c)}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${r.map((v, i) => `<td class="${numeric[i] ? "number" : ""}">${show(v)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
function drawInto(box, option, click, anywhere) {
  const chart = echarts.init(box);
  chart.setOption(option);
  if (click) chart.on("click", click);
  if (anywhere) chart.getZr().on("click", (e) => { const at = [e.offsetX, e.offsetY]; if (chart.containPixel("grid", at)) anywhere(chart.convertFromPixel("grid", at)[0]); });
  charts.push(chart);
  return chart;
}
function drawCard(c) {
  const box = $(`c-${c.id}`), type = chosen[c.id] ?? c.types[0], old = echarts.getInstanceByDom(box);
  if (old) { charts = charts.filter((x) => x !== old); old.dispose(); }
  const table = c.table();
  box.classList.toggle("table", type === "table");
  if (!table.rows.some((r) => r.some((v) => typeof v === "number"))) box.innerHTML = `<div class="empty">${c.empty ?? "No data for this combination of filters. Try “Reset filters”."}</div>`;
  else if (type === "table") box.innerHTML = tableHtml(table);
  else { box.innerHTML = ""; drawInto(box, c.draw(type, box), c.click, c.clickColumn); }
}
const kpi = (value, text, small, page) => `<${page ? `a href="#/${page}"` : "div"} class="kpi"><b>${value}</b>${text}<small>${small}</small></${page ? "a" : "div"}>`;
const wide = (labels, series, first) => ({ columns: [first, ...series.map((s) => s.name)], rows: labels.map((l, i) => [l, ...series.map((s) => round(s.data[i], 2))]) });
const ALL = ["months", "mode", "type", "borough", "day"];

// ---------- Charts used on the pages ----------
const hourSeries = (asShare) => modes().map((mode) => {
  const hours = byHour(mode), total = sum(hours);
  return { name: mode, color: modeColour(mode), data: asShare ? hours.map((v) => v == null || !total ? null : round(100 * v / total, 2)) : hours.map((v) => round(v, 0)) };
});
const C = {
  hours: () => card("hours", "When do people travel?", "Percent of each mode’s riders in each hour", ALL, ["line", "area", "bar"],
    (t) => plot(t, HOURS, hourSeries(true), { unit: "%", format: (n) => n }), () => wide(HOURS, hourSeries(true), "Hour")),
  trend: (size) => {
    const drill = () => choice.drill;
    const monthly = (index) => modes().map((mode) => {
      const data = months().map((m) => perDay(mode, [m])), known = data.filter((v) => v != null), mean = sum(known) / known.length;
      return { name: mode, color: modeColour(mode), data: data.map((v) => v == null ? null : index ? round(100 * v / mean) : round(v, 0)) };
    });
    const dates = () => { const start = Date.UTC(2023, drill(), 1), n = new Date(Date.UTC(2023, drill() + 1, 0)).getUTCDate(); return range([0, n]).map((i) => ({ index: Math.round((start - Date.UTC(2023, 0, 1)) / 864e5) + i, label: `${i + 1} ${MONTHS[drill()]}` })); };
    const daily = () => modes().map((mode) => ({ name: mode, color: modeColour(mode), data: dates().map((d) => groups(mode).length ? sum(groups(mode).map((g) => g.daily[d.index])) : null) }));
    return card("trend", drill() == null ? "How does demand change through the year?" : `Riders on each day of ${MONTHS[drill()]}`,
      drill() == null ? "Riders per day. Index: 100 is the average of the months shown. Click a month to see its days" : "All day types, including holidays", drill() == null ? ALL : ["mode", "type", "borough"], ["index", "line", "bar"],
      (t) => drill() == null ? plot(t === "index" ? "line" : t, months().map((m) => MONTHS[m]), monthly(t === "index"), { zero: t !== "index", format: t === "index" ? (n) => n : count, name: t === "index" ? "The axis does not start at 0" : "" })
        : plot(t === "bar" ? "bar" : "line", dates().map((d) => d.label), daily()),
      () => drill() == null ? wide(months().map((m) => MONTHS[m]), monthly(chosen.trend === undefined || chosen.trend === "index"), "Month") : wide(dates().map((d) => d.label), daily(), "Date"),
      { size, control: drill() == null ? "" : '<button type="button" data-back>All months</button>',
        clickColumn: (i) => { if (drill() == null) { choice.drill = months()[i]; render(); } } });
  },
  heat: (mode) => {
    const values = () => DAYS.map((_, c) => byHour(mode, [c]));
    return card(`heat${mode}`, mode === "Bus" ? "When do buses get busy?" : "When does the subway get busy?", "Average riders per hour, without holidays. Darker is busier", mode === "Bus" ? ["months", "type", "borough"] : ["months", "borough"], ["heat", "line"],
      (t) => t === "heat" ? heat(HOURS.map((h) => h.slice(0, 2)), DAYS, values().flatMap((row, y) => row.map((v, x) => [x, y, v])), { low: mode === "Bus" ? "low" : "low-subway", high: mode === "Bus" ? "bus" : "subway", unit: " riders" })
        : plot("line", HOURS, [["Average weekday", CLASSES.Weekday, false], ["Average weekend day", CLASSES.Weekend, true]].map(([name, classes, dash]) => ({ name, dash, color: modeColour(mode), data: byHour(mode, classes) }))),
      () => wide(HOURS, DAYS.map((name, i) => ({ name, data: values()[i] })), "Hour"));
  },
  dayTypes: () => {
    const series = () => modes().map((mode) => ({ name: mode, color: modeColour(mode), data: ["Weekday", "Weekend", "Holiday"].map((d) => round(perDay(mode, months(), CLASSES[d]), 0)) }));
    return card("dayTypes", "How different are weekends and holidays?", "Average riders per day", ["months", "mode", "type", "borough"], ["bar", "row"], (t) => plot(t, ["Weekday", "Weekend", "Holiday"], series()), () => wide(["Weekday", "Weekend", "Holiday"], series(), "Day type"));
  },
  boroughs: () => {
    const series = () => modes().map((mode) => ({ name: mode, color: modeColour(mode), data: BOROUGHS.map((b) => { const rows = D.demand.filter((g) => g.mode === mode && g.borough === b && (mode === "Subway" || state.type === "All" || g.type === state.type)); return round(perDay(mode, months(), CLASSES[state.day], rows), 0); }) }));
    return card("boroughs", "Which borough carries the most riders?", "Average riders per day. Click a borough to filter the page", ["months", "mode", "type", "day"], ["bar", "row"], (t) => plot(t, BOROUGHS, series()), () => wide(BOROUGHS, series(), "Borough"),
      { click: (p) => { state.borough = BOROUGHS[p.dataIndex]; render(); }, note: "“Other” holds 22 bus routes without one borough. Staten Island has subway data for two stations." });
  },
  top: (kind) => {
    const list = () => { const days = dayCount(); return places(kind).map((p) => ({ p, riders: days ? placeRiders(p) / days : 0 })).sort((a, b) => b.riders - a.riders); };
    const mode = kind === "Station" ? "Subway" : "Bus";
    return card(`top${mode}`, kind === "Station" ? "Which stations are busiest?" : "Which bus routes are busiest?", "Average riders per day. Click a bar for details", kind === "Station" ? ["months", "borough", "day"] : ["months", "type", "borough", "day"], ["row"],
      () => { const top = list().slice(0, choice.rank); return plot("row", top.map((r) => r.p.name.length > 34 ? `${r.p.name.slice(0, 33)}…` : r.p.name), [{ name: "Riders per day", color: modeColour(mode), data: top.map((r) => round(r.riders, 0)) }]); },
      () => ({ columns: ["Place", kind, "Borough", "Riders per day"], rows: list().map((r, i) => [i + 1, r.p.name, r.p.borough, round(r.riders, 0)]) }),
      { height: "tall", click: (p) => showPlace(list()[p.dataIndex].p), note: kind === "Station" ? "Includes the two tram stations." : "" });
  },
  stationMap: () => {
    const list = () => { const days = dayCount(); return places("Station").map((p) => ({ p, riders: days ? placeRiders(p) / days : 0 })); };
    const missing = () => D.places.filter((p) => p.kind === "Station" && !p.riders && inBorough(p));
    return card("stationMap", "Where are the busy stations?", "Circle size is riders per day. Grey: no data. Scroll to zoom, drag to move", ["months", "borough", "day"], ["map"],
      (_, box) => { const top = Math.max(...list().map((r) => r.riders)); return map([{ name: "Stations", type: "scatter", itemStyle: { color: colour("subway"), opacity: .65 }, data: list().map((r) => ({ value: [r.p.lon, r.p.lat, r.riders], place: r.p, symbolSize: 4 + 26 * Math.sqrt(r.riders / top) })) },
        { name: "No data", type: "scatter", itemStyle: { color: colour("quiet") }, symbolSize: 5, data: missing().map((p) => ({ value: [p.lon, p.lat, null], place: p })) }], (p) => p.data.place ? `${esc(p.data.place.name)}<br><b>${p.value[2] == null ? "No data" : `${count(p.value[2])} riders per day`}</b>` : "", box); },
      () => ({ columns: ["Station", "Borough", "Latitude", "Longitude", "Riders per day"], rows: list().map((r) => [r.p.name, r.p.borough, r.p.lat, r.p.lon, round(r.riders, 0)]) }),
      { height: "tall", click: (p) => p.data.place?.riders && showPlace(p.data.place) });
  },
  concentration: () => {
    const series = () => [["Bus route", "Bus"], ["Station", "Subway"]].map(([kind, mode]) => { const riders = places(kind).map((p) => placeRiders(p)).sort((a, b) => b - a), total = sum(riders); return { name: kind === "Station" ? "Stations" : "Bus routes", color: modeColour(mode), data: range([0, 11]).map((i) => total ? round(100 * sum(riders.slice(0, Math.round(riders.length * i / 10))) / total) : null) }; });
    const labels = range([0, 11]).map((i) => `${i * 10}%`);
    return card("concentration", "Do a few places carry most riders?", "Percent of riders carried by the busiest places, from the busiest to the quietest", ["months", "type", "borough", "day"], ["line", "area"], (t) => plot(t, labels, series(), { unit: "%", format: (n) => n }), () => wide(labels, series(), "Busiest share of places"), { height: "tall" });
  },
  speedTable: () => {
    const rows = () => BOROUGHS.map((b) => Object.values(PERIODS).map((p) => round(mph(D.speeds.filter((s) => s.borough === b && (state.type === "All" ? s.type !== "Express" : s.type === state.type)), range(p)))));
    return card("speedTable", "Where and when are buses slowest?", "Average mph, Monday to Friday. Darker is slower. “All” leaves out express buses, which use highways", ["months", "type"], ["heat", "bar"],
      (t) => { if (t === "bar") return plot("bar", Object.keys(PERIODS), BOROUGHS.map((name, i) => ({ name, data: rows()[i], color: ["#257de0", "#f47230", "#00a884", "#8a63d2", "#c2456f", "#7a8594"][i] })), { unit: " mph", format: (n) => n });
        return heat(Object.keys(PERIODS), BOROUGHS, rows().flatMap((r, y) => r.map((v, x) => [x, y, v])), { low: "bus", high: "low", labels: true, unit: " mph", format: (n) => n, empty: "No such buses" }); },
      () => ({ columns: ["Borough", ...Object.keys(PERIODS)], rows: BOROUGHS.map((b, i) => [b, ...rows()[i]]) }), { click: (p) => { state.borough = BOROUGHS[p.value?.[1] ?? p.seriesIndex]; render(); }, note: "Click a row to filter the page." });
  },
  speedHours: () => {
    const types = () => TYPES.filter((t) => state.type === "All" || t === state.type);
    const series = () => types().map((name) => ({ name, color: { Local: colour("bus"), Limited: colour("quiet"), SBS: colour("third"), Express: colour("subway") }[name], data: HOURS.map((_, h) => round(mph(D.speeds.filter((s) => inBorough(s) && s.type === name), [h]))) })).filter((s) => s.data.some((v) => v != null));
    return card("speedHours", "How does speed change through the day?", "Average mph by type of bus, Monday to Friday", ["months", "type", "borough"], ["line", "bar"], (t) => plot(t, HOURS, series(), { unit: " mph", format: (n) => n }), () => wide(HOURS, series(), "Hour"));
  },
  loss: (height = "tall") => {
    const series = () => [["am", "Morning, 07:00 to 08:59", "quiet"], ["pm", "Afternoon, 14:00 to 18:59", "bus"]].map(([peak, name, c]) => ({ name, color: colour(c), data: BOROUGHS.map((b) => round(lost(SEGMENTS.filter((s) => s.borough === b && (state.type === "All" || s.route_type === state.type)), peak).percent)) }));
    return card("loss", "How much speed is lost at each peak?", "Percent slower than the same segments from 21:00 to 23:59", ["type"], ["row", "bar"], (t) => plot(t, BOROUGHS, series(), { unit: "%", format: (n) => n }), () => wide(BOROUGHS, series(), "Borough"),
      { click: (p) => { state.borough = BOROUGHS[p.dataIndex]; render(); }, height, note: "Full year: a segment needs 250 trips." });
  },
  worst: () => {
    const list = () => segments().map((s) => ({ s, hours: (s.peak_minutes - s.baseline_minutes) / 60 })).sort((a, b) => b.hours - a.hours);
    const name = (s) => `${s.route_id} ${s.from_stop} to ${s.to_stop}`;
    return card("worst", "Which segments lose the most bus time?", "Bus-hours lost at peak in 2023. Click a bar for its speed by hour", ["type", "borough"], ["row"],
      () => { const top = list().slice(0, choice.rank); return plot("row", top.map(({ s }) => name(s).length > 46 ? `${name(s).slice(0, 45)}…` : name(s)), [{ name: "Bus-hours lost", color: colour("bus"), data: top.map((r) => round(r.hours, 0)) }]); },
      () => ({ columns: ["Route", "From", "To", "Borough", "Type", "Speed lost %", "Bus-hours lost"], rows: list().map(({ s, hours }) => [s.route_id, s.from_stop, s.to_stop, s.borough, s.route_type, round(100 * (1 - s.baseline_minutes / s.peak_minutes)), round(hours, 0)]) }),
      { height: "tall", click: (p) => showSegment(list()[p.dataIndex].s), note: "Full year: a segment needs 250 trips." });
  },
  segmentMap: () => {
    const percent = (s) => 100 * (1 - s.baseline_minutes / s.peak_minutes);
    const line = (s) => ({ coords: [[s.from_longitude, s.from_latitude], [s.to_longitude, s.to_latitude]], segment: s });
    return card("segmentMap", "Where is 30% or more of the speed lost?", "Straight lines between stops. Click a line for its speed by hour", ["type", "borough"], ["map"],
      (_, box) => { const rows = segments(), part = (name, test, c, width) => ({ name, type: "lines", progressive: 0, coordinateSystem: "cartesian2d", itemStyle: { color: colour(c) }, lineStyle: { color: colour(c), width, opacity: .75 }, data: rows.filter(test).map(line) });
        return map([part("Less than 30%", (s) => percent(s) < 30, "quiet", 1), part("30% or more", (s) => percent(s) >= 30, "bus", 2)], (p) => { const s = p.data.segment; return s ? `${esc(s.route_id)} ${esc(s.from_stop)} to ${esc(s.to_stop)}<br><b>${round(percent(s))}% of speed lost</b>` : ""; }, box, true); },
      () => ({ columns: ["Route", "From", "To", "Borough", "Speed lost %"], rows: segments().map((s) => [s.route_id, s.from_stop, s.to_stop, s.borough, round(percent(s))]) }), { height: "tall", click: (p) => p.data.segment && showSegment(p.data.segment), note: "Full year." });
  },
  vehicles: () => {
    const series = () => [{ name: "Bus speed", color: colour("bus"), data: Q9.map((r) => r.mph) }, { name: "Vehicles counted", color: colour("quiet"), data: Q9.map((r) => r.vehicles) }];
    return card("vehicles", "Are buses slower when more vehicles pass?", "The daytime average is 100. 14 counting sites on 7 streets, not the whole city", [], ["line"], () => plot("line", HOURS, series(), { format: (n) => n }), () => wide(HOURS, series(), "Hour"), { height: "tall" });
  },
  scatter: () => {
    const rows = () => SCATTER.filter((r) => inBorough(r) && (state.type === "All" || r.route_type === state.type));
    return card("scatter", "Are busy routes also slow?", "One dot is one route. Blue: more riders and slower than the median of its type. Click a dot for details", ["type", "borough"], ["scatter"],
      () => { const one = rows()[0], part = (name, test, c) => ({ name, type: "scatter", symbolSize: 10, itemStyle: { color: colour(c), opacity: .8 }, data: rows().filter(test).map((r) => ({ value: [r.riders_per_day, r.speed_mph], row: r })) });
        const medians = state.type === "All" ? undefined : { silent: true, symbol: "none", lineStyle: { color: colour("muted"), type: "dashed" }, label: { show: false }, data: [{ xAxis: one.median_riders_of_type }, { yAxis: one.median_speed_of_type }] };
        return base({ legend: undefined, grid: { left: 24, right: 24, top: 34, bottom: 26, containLabel: true }, xAxis: { type: "value", name: "Riders per day, Monday to Friday", nameLocation: "middle", nameGap: 26, axisLabel: { formatter: short } }, yAxis: { type: "value", name: "mph" },
          tooltip: { trigger: "item", formatter: (p) => `<b>${esc(p.data.row.route_id)}</b> ${esc(p.data.row.borough)}, ${esc(p.data.row.route_type)}<br>${count(p.value[0])} riders per day<br>${p.value[1]} mph<br>${esc(p.data.row.quadrant)}` },
          series: [{ ...part("Other routes", (r) => r.quadrant !== "Busy and slow", "quiet"), markLine: medians }, part("Busy and slow", (r) => r.quadrant === "Busy and slow", "bus")] }); },
      () => ({ columns: ["Route", "Borough", "Type", "Riders per day", "mph", "Group"], rows: rows().map((r) => [r.route_id, r.borough, r.route_type, r.riders_per_day, r.speed_mph, r.quadrant]) }),
      { height: "tall", click: (p) => p.data.row && showPlace(D.places.find((x) => x.kind === "Bus route" && x.id === p.data.row.route_id)), note: "Full year. Choose one type to see its median lines." });
  },
  fullest: () => {
    const list = () => { const by = Map.groupBy(loadRows(), (r) => `${r.route_id} ${r.direction}`);
      const all = [...by].map(([name, rows]) => ({ name, hours: HOURS.map((_, h) => { const here = rows.filter((r) => r.hour === h); return sum(here.map((r) => r.trips_measured)) >= 30 ? round(loadOf(here), 0) : null; }) })).map((r) => ({ ...r, top: Math.max(...r.hours.filter((v) => v != null)) })).filter((r) => isFinite(r.top));
      return all.sort((a, b) => choice.load === "Fullest" ? b.top - a.top : a.top - b.top); };
    return card("fullest", "When are express buses full or empty?", "Percent of 55 seats taken at the fullest point of the route. Blank: under 30 measured trips. Click a row for details", ["borough", "day"], ["heat"],
      () => { const top = list().slice(0, 15); return heat(range([0, 24]), top.map((r) => r.name), top.flatMap((r, y) => r.hours.map((v, x) => [x, y, v])).filter((c) => c[2] != null), { labels: true, max: 100, unit: "% of seats" }); },
      () => ({ columns: ["Route and direction", ...HOURS], rows: list().map((r) => [r.name, ...r.hours]) }),
      { height: "tall", empty: "The capacity data has no separate holidays. Choose another day type.", control: `<select data-load aria-label="Which express buses">${["Fullest", "Emptiest"].map((o) => `<option ${o === choice.load ? "selected" : ""}>${o}</option>`).join("")}</select>`,
        click: (p) => showLoad(list()[p.value[1]].name), note: "April to September only." });
  },
  loadHours: () => {
    const series = () => ["Weekday", "Weekend"].map((d) => ({ name: d, color: colour("bus"), dash: d === "Weekend", data: HOURS.map((_, h) => { const rows = LOAD.filter((r) => inBorough(r) && r.day_type === d && r.hour === h); return sum(rows.map((r) => r.trips_measured)) >= 30 ? round(loadOf(rows)) : null; }) }));
    return card("loadHours", "How full are express buses through the day?", "Average percent of seats taken, weighted by measured trips", ["borough"], ["line", "area"], (t) => plot(t, HOURS, series(), { unit: "%", format: (n) => n }), () => wide(HOURS, series(), "Hour"), { note: "April to September only." });
  },
  quadrants: () => {
    const names = ["Busy and slow", "Busy and quick", "Quiet and slow", "Quiet and quick"], rows = () => SCATTER.filter(inBorough);
    const series = () => TYPES.map((name, i) => ({ name, color: [colour("bus"), colour("quiet"), colour("third"), colour("subway")][i], data: names.map((q) => rows().filter((r) => r.route_type === name && r.quadrant === q).length) }));
    return card("quadrants", "How many routes fall in each group?", "Number of routes. Each route is compared with the median of its own type", ["borough"], ["bar", "row"], (t) => plot(t, names, series()), () => wide(names, series(), "Group"), { note: "Full year." });
  },
  pattern: (kind) => {
    const colours = { "Peak-only": "third", "All-day": "bus", Morning: "subway", "Two-peak": "quiet", Evening: "bus" };
    const series = () => Object.keys(colours).filter((c) => PATTERNS.some((r) => r.kind === kind && r.cluster === c)).map((name) => ({ name, color: colour(colours[name]), data: PATTERNS.filter((r) => r.kind === kind && r.cluster === name).sort((a, b) => a.hour - b.hour).map((r) => round(100 * r.share, 2)) }));
    return card(`pattern${kind[0]}`, kind === "Stations" ? "Which daily patterns do stations have?" : "Which daily patterns do bus routes have?", "Percent of weekday riders in each hour. Every place in a group counts the same", [], ["line", "area", "bar"], (t) => plot(t, HOURS, series(), { unit: "%", format: (n) => n }), () => wide(HOURS, series(), "Hour"), { note: "Groups were found with K-means on the full year." });
  },
  groupMap: () => {
    const list = (c) => places("Station").filter((p) => p.cluster === c), day = dayCount(range([0, 12]), CLASSES.Weekday), size = (p) => sum(p.riders.map((m) => m[0])) / day;
    return card("groupMap", "Where are the station groups?", "Larger circles have more weekday riders. Click a station for details", ["borough"], ["map"],
      (_, box) => map([["Morning", "subway"], ["Two-peak", "quiet"], ["Evening", "bus"]].map(([name, c]) => ({ name, type: "scatter", itemStyle: { color: colour(c), opacity: .75 }, data: list(name).map((p) => ({ value: [p.lon, p.lat, size(p)], place: p, symbolSize: 5 + 24 * Math.sqrt(size(p) / 150000) })) })), (p) => p.data.place ? `${esc(p.data.place.name)}<br><b>${esc(p.seriesName)}</b>, ${count(p.value[2])} riders per weekday` : "", box, true),
      () => ({ columns: ["Station", "Borough", "Group", "Riders per weekday"], rows: places("Station").filter((p) => p.cluster).map((p) => [p.name, p.borough, p.cluster, round(size(p), 0)]) }), { height: "tall", size: "big", click: (p) => p.data.place && showPlace(p.data.place) });
  },
  groupSizes: () => {
    const names = ["All-day", "Peak-only", "Morning", "Two-peak", "Evening"], rows = () => D.places.filter((p) => inBorough(p) && p.cluster), series = () => [{ name: "Places", color: colour("bus"), data: names.map((n) => rows().filter((p) => p.cluster === n).length) }];
    return card("groupSizes", "How many places are in each group?", "The first two are bus routes, the others stations", ["borough"], ["row", "bar"], (t) => plot(t, names, series()), () => wide(names, series(), "Group"), { height: "tall", size: "small", note: "Places under 250 weekday riders are not grouped." });
  },
};

// ---------- Details of one route, station or segment ----------
function openDetail(title, sub, parts) {
  const box = $("detail");
  box.innerHTML = `<div class="top"><div><h2 id="detail-title">${esc(title)}</h2><p class="sub">${esc(sub)}</p></div><button type="button" data-close>Close</button></div>${parts.map((p, i) => `<h3>${p.title}</h3><div class="chart" id="d-${i}"></div>`).join("")}`;
  box.showModal();
  parts.forEach((p, i) => drawInto($(`d-${i}`), p.option));
}
function showPlace(p) {
  const c = modeColour(p.kind === "Station" ? "Subway" : "Bus"), days = MONTHS.map((_, m) => dayCount([m], CLASSES.Weekday)), pattern = p.share ? [{ title: "Percent of weekday riders in each hour", option: plot("bar", HOURS, [{ name: "Riders", color: c, data: p.share.map((v) => round(100 * v, 2)) }], { unit: "%", format: (n) => n }) }] : [];
  openDetail(p.name, `${p.kind} in ${p.borough}, ${p.type}. ${count(sum(p.riders.flat()))} riders in 2023.${p.cluster ? ` Daily pattern: ${p.cluster}.` : ""}`,
    [{ title: "Riders per weekday in each month", option: plot("line", MONTHS, [{ name: "Riders per weekday", color: c, data: p.riders.map((m, i) => round(m[0] / days[i], 0)) }]) }, ...pattern]);
}
function showSegment(s) {
  const l = lost([s]);
  openDetail(`${s.route_id}: ${s.from_stop} to ${s.to_stop}`, `${s.borough}, ${s.route_type}. Loses ${round(l.percent)}% of its late-evening speed at peak, ${count(l.hours)} bus-hours in 2023.`,
    [{ title: "Average mph in each hour, Monday to Friday", option: plot("line", HOURS, [{ name: "Bus speed", color: colour("bus"), data: s.mph_by_hour }], { unit: " mph", format: (n) => n }) }]);
}
function showLoad(name) {
  const [route] = name.split(" "), directions = [...new Set(LOAD.filter((r) => r.route_id === route).map((r) => r.direction))].sort();
  openDetail(route, "Express bus, April to September 2023, weekdays. Hours with under 30 measured trips are left out.",
    [{ title: "Percent of seats taken in each direction", option: plot("line", HOURS, directions.map((d, i) => ({ name: { N: "Northbound", S: "Southbound", E: "Eastbound", W: "Westbound" }[d] ?? d, color: colour(i ? "subway" : "bus"), data: HOURS.map((_, h) => { const rows = LOAD.filter((r) => r.route_id === route && r.direction === d && r.day_type === "Weekday" && r.hour === h); return sum(rows.map((r) => r.trips_measured)) >= 30 ? round(loadOf(rows)) : null; }) })), { unit: "%", format: (n) => n }) }]);
}

// ---------- Pages ----------
const filtered = () => Object.keys(START).some((k) => state[k] !== START[k]);
const niceDate = (text) => { const [, m, d] = text.split("-"); return `${+d} ${MONTHS[m - 1]}`; };
function notices() {
  const full = objects(D.tables.q7_2_fullest_and_emptiest_hour).filter((r) => r.fullest_percent >= 70).sort((a, b) => b.fullest_percent - a.fullest_percent);
  return [...full.map((r) => ({ id: `load-${r.route_id}-${r.direction}`, page: "capacity", title: `${r.route_id} ${r.direction} is close to full at ${HOURS[r.fullest_hour]}`, text: `${r.fullest_percent}% of seats taken on average, from ${r.fullest_trips} measured trips. We call 70% or more close to full.` })),
    ...[...UNUSUAL].sort((a, b) => b.date.localeCompare(a.date)).map((r) => ({ id: `day-${r.date}`, page: "demand", date: r.date, title: `${niceDate(r.date)}: bus demand ${Math.round(100 * (1 - r.ratio_to_usual))}% below its usual level`, text: `${count(r.ridership)} riders on a ${r.day_of_week}${r.day_type === "Holiday" ? ", a federal holiday" : ""}.` })),
    { id: "data-si", page: "places", title: `${D.places.filter((p) => p.kind === "Station" && !p.riders).length} Staten Island stations have no ridership data`, text: "The source does not cover them. They are grey on the station map." },
    { id: "data-load", page: "capacity", title: "Capacity data covers April to September only", text: "It describes express buses. The project has no data on how full local buses or trains are." }];
}
const unread = () => { const read = load("read", []); return notices().filter((n) => !read.includes(n.id)).length; };

const QUESTIONS = [
  ["Q1", "When does demand peak?", "Bus demand is highest at 07:00 and subway demand at 17:00. Seven peak hours carry 55% of weekday bus riders.", "demand", "sql/q1_q3.sql", "report_details/16_eda_1_bus.md"],
  ["Q2", "How does demand change through the year?", "Weekday bus demand is highest in May and 19% lower in December. The subway is lowest in August and highest in October.", "demand", "sql/q1_q3.sql", "report_details/16_eda_1_bus.md"],
  ["Q3", "Which routes and stations are busiest?", "Q58 leads the bus routes with 6.6 million riders, and Times Sq-42 St the stations with 42.7 million.", "places", "sql/q1_q3.sql", "report_details/16_eda_3_busiest_patterns.md"],
  ["Q4", "Where and when are buses slowest?", "In the afternoon peak in every borough. Manhattan is slowest, at 5.3 mph.", "speed", "sql/q4_q5.sql", "report_details/15_sql_1_bus_speed.md"],
  ["Q5", "How much speed is lost at peak times?", "About a quarter compared with the late evening, which adds up to about 1.09 million bus-hours.", "speed", "sql/q4_q5.sql", "report_details/15_sql_1_bus_speed.md"],
  ["Q6", "Are busy routes also slow?", "102 of 346 routes are. Busier local routes tend to be slower, and busier express routes do not.", "capacity", "sql/q6_q7.sql", "report_details/15_sql_2_load.md"],
  ["Q7", "Which express buses are full or empty?", "The average load is 36%. Only 5 of 158 route directions reach 70% in their fullest hour.", "capacity", "sql/q6_q7.sql", "report_details/15_sql_2_load.md"],
  ["Q8", "Which daily patterns exist?", "Bus routes are All-day or Peak-only. Stations are Morning, Two-peak or Evening.", "patterns", "python/cluster_patterns.py", "report_details/16_eda_3_busiest_patterns.md"],
  ["Q9", "Do vehicle counts and bus speed move together?", "Partly. Buses are faster at night, when few vehicles pass. During the day the link is weak and differs between streets.", "speed", "python/traffic_and_speed.py", "report_details/16_eda_2_load_traffic.md"],
];

const ICONS = {
  home: "M3 11 12 4l9 7v9H3zM9 20v-6h6v6", demand: "M3 20h18M5 16l5-6 4 3 6-8", places: "M12 21s7-6.5 7-12a7 7 0 0 0-14 0c0 5.500 7 12 7 12zM12 9v.01", speed: "M4 18a9 9 0 1 1 16 0M12 14l4-5", capacity: "M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM2 20c0-4 3-6 6-6s6 2 6 6M16 5a3 3 0 0 1 0 6M17 14c3 0 5 2 5 6",
  patterns: "M3 12c3-9 6-9 9 0s6 9 9 0", reports: "M6 3h9l4 4v14H6zM9 12h7M9 16h7", explorer: "M3 5h18v14H3zM3 10h18M9 5v14", notifications: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4", settings: "M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4", collapse: "M15 5l-7 7 7 7", menu: "M4 6h16M4 12h16M4 18h16",
};
const icon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
const quick = (names) => `<ul class="links">${names.map((n) => `<li><a href="#/${n}">${icon(n)}${PAGES[n].name}</a></li>`).join("")}</ul>`;

const PAGES = {
  home: { name: "Home", title: "Overview", uses: ALL,
    html: () => {
      const speed = lost(segments()), afternoon = mph(speedRows(), range(PERIODS["PM peak"])), busy = SCATTER.filter((r) => inBorough(r) && (state.type === "All" || r.route_type === state.type)), express = loadOf(LOAD.filter(inBorough)), when = state.day === "All days" ? "day, all day types" : state.day.toLowerCase() + (state.day === "Weekend" ? " day" : "");
      const change = (mode) => { const now = perDay(mode), year = perDay(mode, range([0, 12])); return months().length === 12 || !year || now == null ? "Full year" : `${now >= year ? "+" : "−"}${Math.abs(100 * (now / year - 1)).toFixed(1)}% against the full year`; };
      return `<p class="lead">When and where New York travels, where its buses lose time, and which express buses are close to full. Every number describes 2023.</p><div class="kpis">
      ${modes().map((m) => kpi(perDay(m) == null ? "No data" : short(perDay(m)), `${m} riders on an average ${when}`, change(m), "demand")).join("")}
      ${kpi(afternoon ? `${afternoon.toFixed(1)} mph` : "No data", "bus speed in the afternoon peak", state.type === "All" ? "Without express buses" : `${state.type} buses`, "speed")}
      ${kpi(speed.percent == null ? "No data" : `${Math.round(speed.percent)}%`, "slower at peak than late evening", speed.hours == null ? "" : `${short(speed.hours)} bus-hours lost in 2023`, "speed")}
      ${kpi(busy.length ? `${busy.filter((r) => r.quadrant === "Busy and slow").length} of ${busy.length}` : "No data", "bus routes are busy and slow", "Compared with their own type", "capacity")}
      ${kpi(express == null ? "No data" : `${Math.round(express)}%`, "of express seats taken on average", "April to September, all days", "capacity")}</div>`;
    },
    cards: () => [C.trend(), C.hours(), C.boroughs(), C.loss("")],
    after: () => `<section class="card"><h2>Notable days of 2023</h2><p class="sub">The latest days on which bus demand was more than 25% from its usual level</p><ul class="events">${notices().filter((n) => n.date).slice(0, 5).map((n) => `<li>${n.title}<small>${n.text}</small></li>`).join("")}</ul><a href="#/notifications">See all notifications</a></section>
      <section class="card no-print"><h2>Quick access</h2><p class="sub">Open a dashboard or the results</p>${quick(["demand", "places", "speed", "capacity", "patterns", "reports", "explorer"])}</section>` },
  demand: { name: "Demand analytics", title: "Demand analytics: when does New York travel?", uses: ALL, cards: () => [...modes().map((m) => C.heat(m)), C.trend("wide"), C.dayTypes(), C.boroughs()] },
  places: { name: "Routes and stations", title: "Routes and stations: where are the riders?", uses: ["months", "type", "borough", "day"], cards: () => [C.top("Bus route"), C.top("Station"), C.stationMap(), C.concentration()] },
  speed: { name: "Bus speed", title: "Bus speed: where do buses lose time?", uses: ["months", "type", "borough"],
    html: () => '<p class="lead">Slow buses are not proof of traffic. The travel times include stops, so passengers who board also slow a bus.</p>', cards: () => [C.speedTable(), C.speedHours(), C.loss(), C.worst(), C.segmentMap(), C.vehicles()] },
  capacity: { name: "Capacity performance", title: "Capacity performance: which routes are busy, slow or full?", uses: ["type", "borough", "day"], cards: () => [C.scatter(), C.fullest(), C.quadrants(), C.loadHours()] },
  patterns: { name: "Daily patterns", title: "Daily patterns: which places behave alike?", uses: ["borough"], cards: () => [C.pattern("Bus routes"), C.pattern("Stations"), C.groupMap(), C.groupSizes()] },
  reports: { name: "Reports", title: "Reports: the nine questions and their answers", uses: [],
    html: () => `<div class="bar no-print"><button type="button" data-all>Download all result tables (Excel)</button><a href="${REPO}report/report.md" target="_blank" rel="noopener">Read the report on GitHub</a></div><div class="grid">${QUESTIONS.map(([q, title, answer, page, code, section]) => `<section class="card report"><h2>${q}. ${title}</h2><p>${answer}</p><div class="go"><a href="#/${page}">Open the charts</a><a href="${REPO}${code}" target="_blank" rel="noopener">${code.startsWith("sql") ? "SQL" : "Python"}</a><a href="${REPO}${section}" target="_blank" rel="noopener">Report section</a></div></section>`).join("")}</div>` },
  explorer: { name: "Data explorer", title: "Data explorer: search and export the result tables", uses: [], html: () => explorerHtml() },
  notifications: { name: "Notifications", title: "Notifications: unusual days and limits of the data", uses: [],
    html: () => { const read = load("read", []); return `<p class="lead">These notes were found in the 2023 data. They are not live alerts.</p><div class="bar no-print"><button type="button" data-read>Mark all as read</button></div><section class="card wide"><ul class="events">${notices().map((n) => `<li class="${read.includes(n.id) ? "" : "unread"}">${n.title}<small>${n.text} <a href="#/${n.page}">Open the charts</a></small></li>`).join("")}</ul></section>`; } },
  settings: { name: "Settings", title: "Settings", uses: [],
    html: () => { const radio = (name, value, text) => `<label><input type="radio" name="${name}" value="${value}" ${String(load(name, name === "theme" ? "light" : 10)) === value ? "checked" : ""}> ${text}</label>`;
      return `<section class="card wide"><fieldset><legend>Theme</legend>${radio("theme", "light", "Light")}${radio("theme", "dark", "Dark")}</fieldset><fieldset><legend>Length of the ranked lists</legend>${radio("rank", "10", "Top 10")}${radio("rank", "15", "Top 15")}</fieldset>
      <fieldset><legend>Side menu</legend><label><input type="checkbox" name="collapsed" ${load("collapsed", false) ? "checked" : ""}> Show icons only</label></fieldset><p class="sub">Settings are saved in this browser only.</p><div><button type="button" data-forget>Restore the original settings</button></div></section>`; } },
};

// ---------- Data explorer ----------
const explore = { table: "q1_1_riders_by_hour_and_day", text: "", column: null, down: false, shown: 100 };
const explorerRows = () => {
  const { columns, rows } = D.tables[explore.table], words = explore.text.toLowerCase().split(/\s+/).filter(Boolean);
  const found = rows.filter((r) => { const line = r.join(" ").toLowerCase(); return words.every((w) => line.includes(w)); });
  if (explore.column != null) found.sort((a, b) => { const [x, y] = [a[explore.column], b[explore.column]]; if (x == null || y == null) return (x == null) - (y == null); return (typeof x === "number" ? x - y : String(x).localeCompare(String(y), "en", { numeric: true })) * (explore.down ? -1 : 1); });
  return { columns, rows: found };
};
const tableName = (key) => { const [q, ...rest] = key.split("_"); return q === "bus" ? "Unusual days for buses" : `${q.toUpperCase()}: ${rest.filter((w) => !/^\d$/.test(w)).join(" ")}`; };
const explorerHtml = () => `<div class="bar"><label>Table <select data-table>${Object.keys(D.tables).map((k) => `<option value="${k}" ${k === explore.table ? "selected" : ""}>${tableName(k)}</option>`).join("")}</select></label>
  <label>Search <input type="search" data-search value="${esc(explore.text)}" placeholder="For example: Queens SBS"></label><button type="button" data-explore="csv">CSV</button><button type="button" data-explore="xlsx">Excel</button><span id="found" role="status"></span></div><section class="card wide"><div class="table" id="explorer" style="max-height:65vh"></div></section>`;
function drawExplorer() {
  const { columns, rows } = explorerRows(), extra = rows.length - explore.shown;
  $("found").textContent = `${count(rows.length)} rows`;
  $("explorer").innerHTML = (rows.length ? tableHtml({ columns, rows: rows.slice(0, explore.shown) }, explore) : '<div class="empty">No row contains these words.</div>') + (extra > 0 ? `<p><button type="button" data-more>Show ${count(Math.min(extra, 500))} more</button></p>` : "");
}

// ---------- Drawing the page ----------
const page = () => PAGES[location.hash.slice(2)] ? location.hash.slice(2) : "home";
function filterHtml(uses) {
  const pick = (key, label, options, values = options, off = !uses.includes(key === "from" || key === "to" ? "months" : key)) => `<label>${label}<select name="${key}" ${off ? 'disabled title="This page does not use this filter"' : ""}>${options.map((o, i) => `<option value="${values[i]}" ${String(state[key]) === String(values[i]) ? "selected" : ""}>${o}</option>`).join("")}</select></label>`;
  const numbers = range([0, 12]);
  return pick("from", "From month", MONTHS, numbers) + pick("to", "To month", MONTHS, numbers) + pick("mode", "Mode", ["All", "Bus", "Subway"]) + pick("type", "Bus route type", ["All", ...TYPES]) + pick("borough", "Borough", ["All", ...BOROUGHS]) + pick("day", "Day type", Object.keys(CLASSES))
    + '<div class="push"><button type="button" data-reset>Reset filters</button><button type="button" data-print>Export PDF</button></div>';
}
function describeFilters(uses) {
  const all = [["months", "Months", `${MONTHS[state.from]} to ${MONTHS[state.to]}`], ["mode", "Mode", state.mode], ["type", "Bus route type", state.type], ["borough", "Borough", state.borough], ["day", "Day type", state.day]];
  return all.filter(([key]) => uses.includes(key)).map(([, name, value]) => `${name}: ${value}`).join(". ");
}
function render() {
  const now = page(), p = PAGES[now], focus = document.activeElement?.name;
  charts.forEach((c) => c.dispose()); charts = [];
  document.title = `${p.name} | Urban Transportation Analytics`;
  $("page-title").textContent = p.title;
  document.querySelectorAll("#menu a").forEach((a) => a.getAttribute("href") === `#/${now}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  const n = unread();
  $("bell").innerHTML = icon("notifications") + (n ? `<span class="badge">${n}</span>` : "");
  $("bell").setAttribute("aria-label", `Notifications, ${n} unread`);
  $("filters").hidden = !p.uses.length;
  $("filters").innerHTML = p.uses.length ? filterHtml(p.uses) : "";
  const list = p.cards?.() ?? [];
  cards = Object.fromEntries(list.map((c) => [c.id, c]));
  $("content").innerHTML = `<p id="print-filters">${p.uses.length ? describeFilters(p.uses) : ""}</p>${p.html?.() ?? ""}${list.length ? `<div class="grid">${list.map(cardHtml).join("")}${p.after?.() ?? ""}</div>` : ""}`;
  list.forEach(drawCard);
  if (now === "explorer") drawExplorer();
  if (focus && $("filters").elements[focus]) $("filters").elements[focus].focus();
}
function setCollapsed(on) {
  document.body.classList.toggle("collapsed", on);
  $("collapse").setAttribute("aria-expanded", String(!on));
  $("collapse").setAttribute("aria-label", on ? "Expand the menu" : "Collapse the menu");
  store("collapsed", on);
  setTimeout(() => charts.forEach((c) => c.resize()), 200);
}
const setTheme = (name) => { document.documentElement.dataset.theme = name; store("theme", name); };
const menu = (open) => { document.body.classList.toggle("menu-open", open); $("shade").hidden = !open; };

document.addEventListener("change", ({ target: t }) => {
  if (t.form === $("filters")) {
    state[t.name] = ["from", "to"].includes(t.name) ? +t.value : t.value;
    if (state.from > state.to) state[t.name === "from" ? "to" : "from"] = +t.value;  // keep the range valid
    choice.drill = null; render();
  } else if (t.dataset.type) { chosen[t.dataset.type] = t.value; drawCard(cards[t.dataset.type]); }
  else if (t.dataset.save) { const c = cards[t.dataset.save]; if (t.value) saveTable(t.value, c.title, c.table()); t.value = ""; }
  else if ("load" in t.dataset) { choice.load = t.value; render(); }
  else if ("table" in t.dataset) { Object.assign(explore, { table: t.value, column: null, shown: 100 }); drawExplorer(); }
  else if (t.name === "theme") setTheme(t.value);
  else if (t.name === "rank") { choice.rank = +t.value; store("rank", choice.rank); }
  else if (t.name === "collapsed") setCollapsed(t.checked);
});
document.addEventListener("input", ({ target: t }) => { if ("search" in t.dataset) { explore.text = t.value; explore.shown = 100; drawExplorer(); } });
document.addEventListener("click", ({ target }) => {
  if (target === $("detail")) return $("detail").close();  // a click outside the box
  const b = target.closest("button"), d = b?.dataset;
  if (target.closest("#menu a") || target === $("shade")) menu(false);
  if (!b) return;
  if (b.id === "collapse") setCollapsed(!document.body.classList.contains("collapsed"));
  else if (b.id === "open-menu") menu(true);
  else if ("reset" in d) { Object.assign(state, START); choice.drill = null; render(); }
  else if ("print" in d) { printing(true); Promise.all([...document.querySelectorAll(".print-copy")].map((image) => image.decode())).then(() => window.print()); }
  else if ("back" in d) { choice.drill = null; render(); }
  else if ("close" in d) $("detail").close();
  else if ("read" in d) { store("read", notices().map((n) => n.id)); render(); }
  else if ("forget" in d) { ["theme", "rank", "collapsed", "read"].forEach((k) => localStorage.removeItem(`uta-${k}`)); choice.rank = 10; setTheme("light"); setCollapsed(false); render(); }
  else if ("sort" in d) { const i = +d.sort; explore.down = explore.column === i ? !explore.down : false; explore.column = i; drawExplorer(); }
  else if ("more" in d) { explore.shown += 500; drawExplorer(); }
  else if (d.explore) saveTable(d.explore, explore.table, explorerRows());
  else if ("all" in d) download("all_results.xlsx", toExcel(Object.entries(D.tables).map(([name, t]) => ({ name, ...t }))), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape") menu(false); });
$("filters").addEventListener("submit", (e) => e.preventDefault());
$("detail").addEventListener("close", () => { charts = charts.filter((c) => { const inside = $("detail").contains(c.getDom()); if (inside) c.dispose(); return !inside; }); });
window.addEventListener("hashchange", () => { choice.drill = null; if ($("detail").open) $("detail").close(); render(); scrollTo(0, 0); $("content").focus({ preventScroll: true }); });
let waiting; window.addEventListener("resize", () => { clearTimeout(waiting); waiting = setTimeout(() => charts.forEach((c) => c.resize()), 150); });
// A picture of each chart scales to the paper, which the live chart does not do in time.
function printing(on) {
  document.querySelectorAll(".print-copy").forEach((image) => image.remove());
  if (on) charts.forEach((c) => { const image = new Image(); image.className = "print-copy"; image.alt = ""; image.src = c.getDataURL({ pixelRatio: 2, backgroundColor: colour("card") }); c.getDom().after(image); });
  document.body.classList.toggle("printing", on);
}
window.addEventListener("beforeprint", () => { if (!document.body.classList.contains("printing")) printing(true); });  // Ctrl + P
window.addEventListener("afterprint", () => printing(false));

$("menu").innerHTML = Object.entries(PAGES).map(([key, p]) => `<li><a href="#/${key}" title="${p.name}">${icon(key)}<span class="label">${p.name}</span></a></li>`).join("");
$("collapse").innerHTML = `${icon("collapse")}<span class="label">Collapse the menu</span>`;
$("open-menu").innerHTML = icon("menu");
$("gear").innerHTML = icon("settings");
choice.rank = load("rank", 10);
setTheme(load("theme", "light"));
setCollapsed(load("collapsed", false));
render();
