# GUI options for the Roblox CCU tracker (Windows desktop, live charts, 10k+ row table), as of 2026-12-10

All registry data below was read on 2026-12-10 from the registries' own JSON (PyPI `upload_time`, npm `time`, crates.io `created_at`), GitHub's API via `gh api` (archived flag, last commit), and jsDelivr's file-listing API (file sizes, no files downloaded). Quotes are copied word for word from the raw page (raw.githubusercontent.com or the page HTML), read 2026-12-10. Tiers follow `wiki/references/Research Rules.md`. Nothing was installed, downloaded or run.

## Q1. Current versions, licences and maintenance status

### Takeaway
None of the candidate repos is archived, and every one had a commit in the last ~5 weeks. Three things matter for the choice: **Qt Charts is GPL-3 or commercial only and deprecated since Qt 6.10**; **iced's last release is a year old** (0.14.0, 2025-12-07), though its repo is active; and **uPlot's last npm release is 1.6.32 from 2025-03-14**, though its repo had a commit today. Confidence: High (Tier 1 registries and repos).

### Cited Findings

**Python packages (PyPI JSON, latest version, first upload time of that version, licence field)**

| Package | Version | Released | Licence | Notes |
|---|---|---|---|---|
| pywebview | 6.2.1 | 2026-04-15 | BSD 3-Clause | Windows deps: `pythonnet`, `proxy_tools`, `bottle`, `typing_extensions` |
| PySide6 | 6.12.1 | 2026-12-01 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | meta-package; real payload is PySide6-Essentials + PySide6-Addons |
| PySide6-Essentials | 6.12.1 | 2026-12-01 | same | win_amd64 wheel 81,906,382 bytes |
| PySide6-Addons | 6.12.1 | 2026-12-01 | same | win_amd64 wheel 40,544,147 bytes |
| PyQt6 | 6.12.1 | 2026-11-14 | GPL-3.0-only | |
| pyqtgraph | 0.14.0 | 2025-11-16 | MIT | |
| nicegui | 4.1.0 | 2026-11-24 | MIT | deps: fastapi, python-socketio, uvicorn; `native` extra pulls `pywebview<7,>=5.0.1` |
| dash | 4.5.2 | 2026-11-27 | MIT | |
| dash-ag-grid | 35.3.0 | 2026-07-15 | MIT | |
| plotly (Python) | 7.2.0 | 2026-11-24 | MIT | |
| streamlit | 1.68.0 | 2026-12-01 | Apache-2.0 | deps include pandas and pyarrow |
| flet | 1.1.4 | 2026-11-26 | Apache-2.0 | |
| flet-charts | 1.1.4 | 2026-11-26 | Apache-2.0 | separate package for charts |

Sources: `https://pypi.org/pypi/<name>/json` for each name above (Tier 1).

**Rust crates (crates.io API, max stable version)**

| Crate | Version | Released | Licence | MSRV |
|---|---|---|---|---|
| tauri | 2.13.0 | 2026-11-28 | Apache-2.0 OR MIT | 1.92 |
| egui / eframe / egui_extras | 0.38.0 | 2026-12-01 | MIT OR Apache-2.0 | 1.95 |
| egui_plot | 0.39.0 | 2026-12-01 | MIT OR Apache-2.0 | 1.95 |
| iced | 0.14.0 | 2025-12-07 | MIT | 1.88 |
| slint | 1.19.1 | 2026-11-24 | GPL-3.0-only OR LicenseRef-Slint-Royalty-free-2.0 OR LicenseRef-Slint-Software-3.0 | 1.95 |

Sources: `https://crates.io/api/v1/crates/<name>` (Tier 1). All MSRVs are below the PC's cargo 1.100.

**npm packages (registry JSON, `dist-tags.latest`, `time[version]`)**

| Package | Version | Published | Licence |
|---|---|---|---|
| uplot | 1.6.32 | 2025-03-14 | MIT |
| echarts | 6.1.0 | 2026-05-19 | Apache-2.0 |
| chart.js | 4.6.3 | 2026-12-06 | MIT |
| plotly.js-dist-min | 4.3.1 | 2026-11-27 | MIT |
| lightweight-charts | 5.4.0 | 2026-12-09 | Apache-2.0 (plus attribution, see Q3) |
| @tanstack/virtual-core | 3.20.0 | 2026-12-10 | MIT |
| tabulator-tables | 6.7.1 | 2026-10-22 | MIT |
| ag-grid-community | 37.0.0 | 2026-12-09 | MIT |
| @tauri-apps/cli, @tauri-apps/api | 2.13.0 | 2026-11-28 | Apache-2.0 OR MIT |

Sources: `https://registry.npmjs.org/<name>` (Tier 1).

**Repo status (`gh api repos/<repo>`; archived flag and newest commit on the default branch)** — all `archived: false`:
- leeoniya/uPlot: last commit 2026-12-10; apache/echarts 2026-12-10; chartjs/Chart.js 2026-12-06; plotly/plotly.js 2026-12-10; tradingview/lightweight-charts 2026-12-09; TanStack/virtual 2026-12-10; tabulator-tables/tabulator (olifolkerd/tabulator redirects here) 2026-11-19; ag-grid/ag-grid 2026-12-10; tauri-apps/tauri 2026-12-10; emilk/egui 2026-12-08; emilk/egui_plot 2026-12-01; iced-rs/iced 2026-12-10; slint-ui/slint 2026-12-10; r0x0r/pywebview 2026-12-09; zauberzeug/nicegui 2026-12-10; plotly/dash 2026-12-03; streamlit/streamlit 2026-12-10; flet-dev/flet 2026-11-30; pyqtgraph/pyqtgraph 2026-11-06 — [GitHub API](https://api.github.com/repos/leeoniya/uPlot) (Tier 1, one call per repo).
- uPlot tags: newest are `wip`, `1.6.32`, `1.6.31`, so no release since 1.6.32 — [GitHub tags](https://github.com/leeoniya/uPlot/tags) (Tier 1).
- Qt Charts licence and deprecation: "Qt Charts is available under commercial licenses from The Qt Company . In addition, it is available under the GNU General Public License, version 3 ." and "Note: The Qt Charts module has been deprecated since Qt 6.10. For new projects, use the Qt Graphs module instead." — [Qt Charts docs](https://doc.qt.io/qt-6/qtcharts-index.html), read 2026-12-10 (Tier 1).
- Slint licence: "Royalty-free License ... - Permits use in **proprietary** desktop, mobile, and web applications **at no cost**. Use in embedded systems is excluded." — [slint LICENSE.md](https://github.com/slint-ui/slint/blob/master/LICENSE.md), read 2026-12-10 (Tier 1). (The "..." replaces the link target in the Markdown.)
- AG Grid licensing: "The following packages are MIT licensed: ... ag-grid-community" and "The following packages are Commercial licensed: + ag-grid-enterprise" — [ag-grid LICENSE.txt](https://github.com/ag-grid/ag-grid/blob/latest/LICENSE.txt), read 2026-12-10 (Tier 1).
- iced 0.14.0 was published 2025-12-07; its notes list "`table` widget", "`Animation` API for application code", "Reactive rendering" and "Hot reloading" — [iced release 0.14.0](https://github.com/iced-rs/iced/releases/tag/0.14.0) (Tier 1).

### Inferences
- uPlot's 21 months without an npm release is a slow release cadence, not abandonment: the repo is active today and not archived. For a single-user local tool that pins one file this is low risk, but say so to the owner.
- PySide6 with **QtCharts** would make the app GPL-3 (unless a commercial Qt licence is bought), and QtCharts is deprecated. With PySide6, the plotting choice is really pyqtgraph (MIT) or Qt Graphs.
- iced has no release in a year, so `cargo add iced` gets the December 2025 API; newer work is only on git main.

### Gaps
- Qt Graphs' licence (LGPL or GPL-only) wasn't read this run. The PySide6 QtGraphs page fetched had no licence statement.
- The PyPI licence field for pywebview is a free-text BSD 3-Clause block, not an SPDX expression; the GitHub API reports `BSD-3-Clause` for the repo. That agrees, but the packaged LICENSE file wasn't opened.

## Q2. Which gives the most polished look with the least effort, and how live updates work

### Takeaway
The web route (HTML/CSS + a JS chart lib) gives the most control over dark theme, rounded cards and CSS transitions for the least code, and the same front end works in Edge `--app` mode, pywebview, Tauri or NiceGUI. Live updates differ by stack: SSE/WebSocket on a local server, `evaluate_js`/JS API in pywebview, channels in Tauri, websocket push in NiceGUI, `dcc.Interval` polling or WebSocket callbacks in Dash, fragment reruns in Streamlit, and per-frame redraw in egui. Confidence: Medium (the mechanisms are Tier 1; "most polished for least effort" is a judgement).

### Cited Findings
- **Tauri** offers three ways to push to the front end: "the Tauri event system, using channels or directly evaluating JavaScript code." Events: "The event system is not designed for low latency or high throughput situations. See the [channels section](#channels) for the implementation optimized for streaming data." Channels: "Channels are designed to be fast and deliver ordered data." — [Tauri v2 docs, calling-frontend.mdx](https://github.com/tauri-apps/tauri-docs/blob/v2/src/content/docs/develop/calling-frontend.mdx), read 2026-12-10 (Tier 1).
- **NiceGUI**: "**Tech stack**: Python/FastAPI backend, Vue/Quasar frontend, socket.io for communication" and "**Real-time communication**: WebSocket connection is established after initial page load, kept open for client-server communication"; the feature list includes a "built-in timer to refresh data in intervals (even every 10 ms)" and elements to "interact with tables" — [NiceGUI README](https://github.com/zauberzeug/nicegui/blob/main/README.md), read 2026-12-10 (Tier 1). Its docs have `ui.echart` (demo updates `echart.options['series'][0]['data'][0]` from Python) and an `aggrid_documentation.py` page — [echart_documentation.py](https://github.com/zauberzeug/nicegui/blob/main/website/documentation/content/echart_documentation.py) (Tier 1).
- **NiceGUI native mode** runs on pywebview: "You can enable native mode for NiceGUI by specifying `native=True` in the `ui.run` function." ... "Pick any parameter as it is defined by the internally used [pywebview module]" — [section_configuration_deployment.py](https://github.com/zauberzeug/nicegui/blob/main/website/documentation/content/section_configuration_deployment.py), read 2026-12-10 (Tier 1).
- **Dash** polls by default: "dcc.Interval is a component that will fire a callback periodically." — [dcc.Interval](https://dash.plotly.com/dash-core-components/interval); server push is newer: "WebSocket callbacks let the server stream updates directly to the browser over a persistent connection ... They require a FastAPI or Quart backend." — [Dash live updates](https://dash.plotly.com/live-updates), both read 2026-12-10 (Tier 1).
- **Streamlit** reruns script code: "If run_every is set, Streamlit will also rerun the fragment at the specified interval while the session is active, even if the user is not interacting with your app." — [st.fragment](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment), read 2026-12-10 (Tier 1).
- **pywebview** describes "two way communication between Javascript ↔ Python and DOM support" — [pywebview README](https://github.com/r0x0r/pywebview/blob/master/README.md), read 2026-12-10 (Tier 1).
- **egui**: "`egui` only repaints when there is interaction (e.g. mouse movement) or an animation, so if your app is idle, no CPU is wasted." Its non-goals include "Native looking interface", and it states "immediate mode GUI libraries are easier to use, but less powerful" and "The main disadvantage of immediate mode is it makes layout more difficult." — [egui README](https://github.com/emilk/egui/blob/main/README.md), read 2026-12-10 (Tier 1).
- **iced 0.14** added an "`Animation` API for application code" and "Reactive rendering" — [iced 0.14.0 release](https://github.com/iced-rs/iced/releases/tag/0.14.0) (Tier 1).
- **Flet** charts are a separate package with `LineChart`, `CandlestickChart`, `PlotlyChart`, `MatplotlibChart` and others — [flet-charts README](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-charts/README.md) (Tier 1); the Flet monorepo also has a `flet-datatable2` package — [flet sdk/python/packages](https://github.com/flet-dev/flet/tree/main/sdk/python/packages) (Tier 1).
- **ECharts 6.0** (2025-07-30) shipped "[Feature] [theme] New theme for ECharts 6.0." — [ECharts 6.0.0 release](https://github.com/apache/echarts/releases/tag/6.0.0) (Tier 1); the repo ships a built-in `src/theme/dark.ts` plus extra themes (`dark-blue.js`, `dark-bold.js` and others) in `theme/` — [GitHub contents API](https://github.com/apache/echarts/tree/master/theme) (Tier 1).

### Inferences
- For "big live headline numbers, rounded cards, smooth transitions", plain CSS (`border-radius`, `transition`, CSS variables for the dark palette) does it directly; no Python or Rust GUI toolkit matches that for effort. egui can round corners and animate a bool, but it says outright that a native or highly styled look isn't a goal.
- For this app (one user, one local poller writing SQLite every N seconds), **SSE** (`EventSource` in the page, a streaming response from Python's stdlib server) is enough: it's one-way server-to-page, and the browser reconnects by itself. WebSockets add nothing the page needs to send back besides queries, which can be plain `fetch()` calls.
- Streamlit's rerun model and Dash's polling both re-run Python per tick and re-send chart data; that works but makes smooth, in-place transitions harder than a page that appends points to an existing chart.
- NiceGUI is the strongest "framework" option: Python-only code, ECharts and AG Grid built in, websocket push, and the same pywebview native window. Its costs: FastAPI + uvicorn + socket.io + Vue/Quasar in the stack, and every UI update goes through Python.

### Gaps
- No primary source compared how polished each framework looks; that's judgement and needs a mockup.
- Whether Flet's `DataTable`/`flet-datatable2` virtualizes 10k rows wasn't checked.
- Streamlit's `st.dataframe` performance with 10k rows plus sparkline columns wasn't checked this run.

## Q3. Chart libraries for the web route (size, licence, 100k+ points, shaded band, sparklines, dark theme)

### Takeaway
**uPlot** fits best: about 50 KB, MIT, built for time series, first-class `bands` between two series, sparkline demos, and the fastest render in its author's benchmark. **ECharts** is the richer runner-up (built-in dark theme, LTTB sampling) at about 1.1 MB. Chart.js does bands through `fill` and decimates; Plotly.js is 4.8 MB and slowest in the benchmark; Lightweight Charts needs a visible TradingView attribution, and bands come only from a plugin example. Confidence: High for size, licence and features (Tier 1); Medium for performance (one benchmark from 2023, by uPlot's author, with code).

### Cited Findings

**Sizes of the main browser build (jsDelivr file listing, uncompressed bytes, read 2026-12-10)**

| Library | File | Bytes |
|---|---|---|
| uPlot 1.6.32 | dist/uPlot.iife.min.js (+ uPlot.min.css 1,857) | 51,081 |
| Chart.js 4.6.3 | dist/chart.umd.min.js | 222,343 |
| Lightweight Charts 5.4.0 | dist/lightweight-charts.standalone.production.js | 199,981 |
| ECharts 6.1.0 | dist/echarts.min.js (echarts.simple.min.js: 500,315) | 1,121,883 |
| Plotly.js 4.3.1 | plotly.js-dist-min/plotly.min.js | 4,821,291 |

Source: `https://data.jsdelivr.com/v1/packages/npm/<pkg>@<version>` (Tier 1 CDN metadata).

- **uPlot performance**: "From a cold start it can create an [interactive chart containing 166,650 data points] in 25ms, scaling linearly at [~100,000 pts/ms] afterwards." — [uPlot README](https://github.com/leeoniya/uPlot/blob/master/README.md), read 2026-12-10 (Tier 1 for what uPlot claims about itself).
- **Benchmark table** in the same README, "Date: 2023-03-11", "AMD Ryzen 7 PRO 5850U", "Chrome 113", sorted by cold-start render. Rows (lib, size, done): uPlot v1.6.24 47.9 KB 34 ms; Chart.js v4.2.1 254 KB 38 ms; ECharts v5.4.1 1000 KB 55 ms; Plotly.js v2.18.2 3600 KB 310 ms. Mousemove JS time over 10 s: uPlot 218, Chart.js 1154, ECharts 1943, Plotly.js 1814. Raw data is in `bench/results.json`, and each lib has a bench page linked. — [uPlot README §Performance](https://github.com/leeoniya/uPlot/blob/master/README.md#performance) (Tier 2: the author of a competing lib, with code and raw data; versions are 2023, so today's ECharts 6, Chart.js 4.6 and Plotly 4 may differ). Lightweight Charts isn't in the table.
- **uPlot bands**: the README's feature list links "[High / Low bands]"; the demo config uses `bands: [ { series: [2, 3], fill: "rgba(255,0,0,0.1)", }, ...]` — [high-low-bands.js](https://github.com/leeoniya/uPlot/blob/master/demos/high-low-bands.js), read 2026-12-10 (Tier 1).
- **uPlot sparklines and streaming**: demos `sparklines.html`, `sparklines-bars.html`, `stream-data.html`, `sine-stream.html` exist — [uPlot demos folder](https://github.com/leeoniya/uPlot/tree/master/demos) (Tier 1).
- **uPlot non-features**: "In order to stay lean, fast and focused the following features will not be added: - No general-purpose data parsing, aggregation, or statistical processing." — [uPlot README](https://github.com/leeoniya/uPlot/blob/master/README.md) (Tier 1). Rollups must come from SQLite, which is the plan anyway.
- **Chart.js bands**: "Both [line](./line.md) and [radar](./radar.md) charts support a `fill` option on the dataset object which can be used to create space between two datasets or a dataset and a boundary" — [Chart.js area.md](https://github.com/chartjs/Chart.js/blob/master/docs/charts/area.md); decimation: "The decimation plugin can be used with line charts to automatically decimate data at the start of the chart lifecycle." with algorithms `'lttb'` and `'min-max'` — [decimation.md](https://github.com/chartjs/Chart.js/blob/master/docs/configuration/decimation.md), both read 2026-12-10 (Tier 1).
- **ECharts large data**: the line series default carries the source comment "// Sampling for large data. Can be: 'average', 'max', 'min', 'sum', 'lttb'." with `sampling: 'none',` as the default — [LineSeries.ts](https://github.com/apache/echarts/blob/master/src/chart/line/LineSeries.ts), read 2026-12-10 (Tier 1). Built-in dark theme: see Q2.
- **Plotly.js bands**: the `fill` attribute takes `'tonexty'`, and "*tonextx* and *tonexty* fill between the endpoints of this" trace and the previous one — [scatter/attributes.js](https://github.com/plotly/plotly.js/blob/master/src/traces/scatter/attributes.js), read 2026-12-10 (Tier 1). Quote is cut at the line break in the source.
- **Lightweight Charts attribution**: "This license requires specifying TradingView as the product creator. You shall add the "attribution notice" from the NOTICE file and a link to <https://www.tradingview.com/> to the page of your website or mobile application that is available to your users." — [lightweight-charts README](https://github.com/tradingview/lightweight-charts/blob/master/README.md), read 2026-12-10 (Tier 1). Bands come from a `bands-indicator` plugin example in `plugin-examples/src/plugins/`, not the core API — [GitHub contents](https://github.com/tradingview/lightweight-charts/tree/master/plugin-examples/src/plugins) (Tier 1).

### Inferences
- At 1 h to months with rollups, the main chart should rarely hold more than a few thousand points per series (for example 1 point per pixel). Every library here copes with that. The 100k+ case matters only for raw-resolution zooms, where uPlot and ECharts (with `sampling: 'lttb'`) are the safe picks.
- Sparklines in 10k table rows: virtual scrolling means only about 30 to 60 rows are on screen, so at most that many sparklines exist at once. A 50 KB canvas lib, or a hand-drawn `<canvas>`/SVG polyline per visible row, is cheap. ECharts or Plotly instances per row would be heavy.
- Lightweight Charts is finance-oriented (price scales, attribution link on the page), which suits a CCU tracker less than uPlot.

### Gaps
- No independent (non-uPlot-author) benchmark with code from 2025–2026 comparing these libraries was found this run.
- ECharts' way to draw a band between two series (usually a stacked area with a transparent lower series) wasn't checked in its docs this run; ECharts' option docs render by script.
- Gzipped sizes weren't measured (no download); the figures above are uncompressed minified files.

## Q4. Virtualized tables for 10k+ rows

### Takeaway
A fixed-row-height table is simple to virtualize by hand (render only the rows in view, pad above and below). If a library is wanted: **Tabulator** (MIT, virtual DOM by default, dark "midnight" CSS) is the complete drop-in; **TanStack Virtual** (MIT, headless, ~10–15 KB) gives only the virtualization math; **AG Grid Community** (MIT) virtualizes too, but **its built-in sparklines are in the commercial `ag-grid-enterprise`**. Confidence: High (Tier 1 docs).

### Cited Findings
- **TanStack Virtual**: "A headless, framework‑agnostic virtualization library for rendering massive lists, grids, and tables at 60FPS while giving you full control over markup and styles." and "Lightweight (10–15kb)" — [TanStack Virtual README](https://github.com/TanStack/virtual/blob/main/README.md), read 2026-12-10 (Tier 1).
- **Tabulator**: "the table only renders a subset of the total rows called the window . The window contains all visible rows." — [Tabulator virtual DOM docs](https://tabulator.info/docs/6.3/virtual-dom), read 2026-12-10 (Tier 1; the docs site says "Latest version 6.6.1" while npm has 6.7.1, so the site lags npm). The npm package ships `dist/css/tabulator_midnight.min.css` (30,385 bytes) and `dist/js/tabulator.min.js` (455,489 bytes) — [jsDelivr listing](https://data.jsdelivr.com/v1/packages/npm/tabulator-tables@6.7.1) (Tier 1).
- **AG Grid Community**: "To get around this, the grid only renders what you see on the screen." and "By default the grid will render 10 rows before the first visible row and 10 rows after the last visible row" — [AG Grid DOM virtualisation](https://www.ag-grid.com/javascript-data-grid/dom-virtualisation/), read 2026-12-10 (Tier 1). `ag-grid-community.min.js` is 2,087,239 bytes — [jsDelivr](https://data.jsdelivr.com/v1/packages/npm/ag-grid-community@37.0.0) (Tier 1).
- **AG Grid sparklines are Enterprise**: the sparklines example imports `SparklinesModule` with `from "ag-grid-enterprise"` and registers `SparklinesModule.with(AgChartsCommunityModule)` — [AG Grid sparklines overview](https://www.ag-grid.com/javascript-data-grid/sparklines-overview/), read 2026-12-10 (Tier 1); `ag-grid-enterprise` is "Commercial licensed" per [LICENSE.txt](https://github.com/ag-grid/ag-grid/blob/latest/LICENSE.txt) (Tier 1).
- **egui_extras** (Rust route): "It is much more performant to use [`Self::rows`] or [`Self::heterogeneous_rows`], as those functions will only render the visible rows." — [egui_extras table.rs](https://github.com/emilk/egui/blob/main/crates/egui_extras/src/table.rs), read 2026-12-10 (Tier 1).
- **iced 0.14** added a "`table` widget" — [iced 0.14.0 release](https://github.com/iced-rs/iced/releases/tag/0.14.0) (Tier 1).

### Inferences
- For this app (fixed row height, sort and search done in JS on an array of ~10k objects, or in SQLite), a hand-written virtual list is about 60 to 100 lines of JS and needs no package. Sorting and filtering 10k rows in JS takes milliseconds.
- Tabulator is the pick if the owner wants column resizing, moving and a ready dark theme without writing them. Sparkline cells would be a custom formatter drawing to a `<canvas>`.
- AG Grid Community is overkill here (2 MB), and its sparklines aren't free.

### Gaps
- Whether iced 0.14's `table` widget virtualizes rows wasn't checked.
- Whether `tabulator_midnight` matches a "modern" look without restyling is a visual judgement that needs a mockup.

## Q5. Build and toolchain cost on this PC (Python 3.13, cargo 1.100, Node 24, Edge)

### Takeaway
The local web route costs nothing to set up: Python stdlib plus one vendored JS file, and Edge is already there. pywebview adds pythonnet (Windows). PySide6 is about 122 MB of compressed wheels. Tauri needs the MSVC C++ Build Tools and WebView2 (Node only for a JS framework). The Rust GUI crates all build on cargo 1.100. Confidence: High for requirements (Tier 1); compile times weren't measured.

### Cited Findings
- **Tauri on Windows**: "Tauri uses the Microsoft C++ Build Tools for development as well as Microsoft Edge WebView2. These are both required for development on Windows." and "WebView 2 is already installed on Windows 10 (from version 1803 onward) and later versions of Windows." Node is needed "Only if you intend to use a JavaScript frontend framework" — [Tauri v2 prerequisites](https://github.com/tauri-apps/tauri-docs/blob/v2/src/content/docs/start/prerequisites.mdx), read 2026-12-10 (Tier 1).
- **pywebview on Windows**: the `edgechromium` renderer needs ".NET 6.0+ Desktop Runtime or .NET Framework 4.6.2+, and Edge Runtime installed"; "On Windows the default renderer is chosen in the following order: `edgechromium`, `winui3`." — [pywebview web_engine.md](https://github.com/r0x0r/pywebview/blob/master/docs/guide/web_engine.md), read 2026-12-10 (Tier 1). PyPI lists `pythonnet; sys_platform == "win32"`, `proxy_tools`, `bottle`, `typing_extensions` as its dependencies — [PyPI JSON](https://pypi.org/pypi/pywebview/json) (Tier 1).
- **PySide6 size**: PySide6-Essentials 6.12.1 win_amd64 wheel 81,906,382 bytes; PySide6-Addons 40,544,147 bytes (compressed wheels; installed size is larger) — [PyPI JSON](https://pypi.org/pypi/PySide6-Essentials/json) (Tier 1).
- **Rust MSRVs**: tauri 1.92, egui/eframe/egui_plot 1.95, iced 1.88, slint 1.95 — crates.io (Tier 1); all ≤ cargo 1.100.
- **Streamlit** pulls pandas and pyarrow (`pyarrow!=25.0.0,<27,>=12.0.0`) — [PyPI JSON](https://pypi.org/pypi/streamlit/json) (Tier 1).
- **NiceGUI** pulls fastapi, python-socketio, uvicorn[standard]; `pywebview` only with the `native` extra — [PyPI JSON](https://pypi.org/pypi/nicegui/json) (Tier 1).

### Inferences
- Rust on Windows (MSVC target) already needs the C++ Build Tools, so if `cargo build` works on this PC today, Tauri's main prerequisite is probably already met. This wasn't checked on the PC.
- Tauri, egui and iced all put the GUI in Rust while the poller is Python. That means two languages and a SQLite file shared across processes (fine with WAL), or a Python sidecar process. The Python-only routes avoid that.

### Gaps
- Clean-build compile times for egui, iced, Slint and Tauri on this PC weren't measured (no builds allowed), and no current (2026) measured figures with code were found this run.
- Whether the .NET Framework 4.6.2+ that pywebview needs is on the PC wasn't checked (Windows 11 normally ships .NET Framework 4.8, unverified here).
- The Edge `--app=<url>` switch couldn't be confirmed from a primary source this run: the Chromium switches source file returned 404 from both the GitHub mirror path and googlesource. It's a long-standing Chromium switch, but it isn't verified here.

## Q6. Screenshot-ability for iterative design

### Takeaway
Any web-UI route (local server + Edge, pywebview, Tauri in dev, NiceGUI, Dash, Streamlit, Flet web) can be opened at `http://127.0.0.1:<port>` in a browser automation pane and screenshotted, inspected and resized with no desktop access. PySide6, egui, iced and Slint windows need desktop screenshots. Confidence: Medium (inference from how the tools work; no external source needed).

### Cited Findings
- Tauri, pywebview and NiceGUI native all render the web front end in WebView2 ("Tauri uses Microsoft Edge WebView2 to render content on Windows." — [Tauri prerequisites](https://github.com/tauri-apps/tauri-docs/blob/v2/src/content/docs/start/prerequisites.mdx); pywebview's `edgechromium` renderer — [web_engine.md](https://github.com/r0x0r/pywebview/blob/master/docs/guide/web_engine.md)), so the same HTML can be served to an ordinary browser tab during design (Tier 1).
- egui lists "Native looking interface" as a non-goal and draws its own widgets — [egui README](https://github.com/emilk/egui/blob/main/README.md) (Tier 1). Its output is a native window, not DOM.

### Inferences
- With the web route, design iterations can be checked as screenshots plus DOM/CSS reads (`read_page`, console errors), and mobile or narrow sizes can be emulated. That's a large speed-up for the owner's mockup-first habit.
- For Tauri, the front end can be developed in a browser tab against a mock or HTTP API, but Tauri's `invoke`/channels only exist inside the Tauri window, so live-data screenshots in a plain tab need a fallback data path.

### Gaps
- egui's own screenshot command (viewport screenshot) wasn't checked this run.

## Q7. Recommendation and the exact packages to approve

### Takeaway
**Recommended: Python poller + Python stdlib HTTP server on 127.0.0.1 (JSON endpoints + one SSE stream) + a hand-written HTML/CSS/JS page using uPlot for the main chart (band) and the row sparklines, with a hand-written virtual-scroll table, opened in Edge `--app=` mode.** Add pywebview later only if a dedicated, non-browser window is wanted. The stack needs **exactly one third-party package (uPlot)**, gives full CSS control for the dark, rounded, animated look, can be screenshotted in the browser pane, and keeps everything in Python plus plain JS with no Node build step. Runner-up: **NiceGUI** (Python-only, ECharts + AG Grid built in) if the owner prefers writing no JS at all, at the cost of a bigger dependency tree and AG Grid's sparklines being Enterprise-only. Confidence: Medium (it rests on High-confidence facts, but "best" is a judgement).

### Cited Findings
- uPlot: "A small ([~50 KB min]...), [fast](#performance) chart for time series, lines, areas, ohlc & bars _(MIT Licensed)_" — [uPlot README](https://github.com/leeoniya/uPlot/blob/master/README.md), read 2026-12-10 (Tier 1); bands and sparkline demos (Q3).
- Live push without extra packages: SSE needs only a streaming HTTP response; NiceGUI, Dash and Tauri all require their own stacks for push (Q2 sources).
- pywebview: BSD 3-Clause, 6.2.1 (2026-04-15), repo active 2026-12-09, Windows deps pythonnet, proxy_tools, bottle, typing_extensions — [PyPI](https://pypi.org/pypi/pywebview/json), [GitHub](https://github.com/r0x0r/pywebview) (Tier 1).

### Inferences

**Why the others rank lower for this app**
- PySide6 + QtCharts: GPL-3 or commercial, deprecated since Qt 6.10, about 122 MB of wheels, and native-window screenshots. PySide6 + pyqtgraph is fast and MIT, but making it look "modern" (cards, transitions) takes much more work than CSS.
- Tauri v2: excellent and well maintained (2.13.0, 2026-11-28), but it adds Rust + MSVC + a second process language for a Python backend. It's worth it only for a small distributable .exe; for a personal tool the Edge app window gives the same WebView look.
- egui: fastest to get a working native tool in Rust, and egui_plot 0.39 has a `FilledArea` band ("A filled area between two lines." — [filled_area.rs](https://github.com/emilk/egui_plot/blob/main/egui_plot/src/items/filled_area.rs), Tier 1) and virtualized tables. But it states native/polished look is not a goal, and transitions are limited.
- iced: no release in a year, no built-in chart. Slint: royalty-free for desktop, but no chart widget was found this run (not checked in depth).
- Dash/Streamlit: polling or rerun models; Plotly is 4.8 MB. Flet: Flutter look, charts in a separate package; table virtualization unchecked.

**Exact packages for the recommended stack (owner approves each one)**

| # | Package | Registry name | Publisher / repo | Official page | Licence | Version (2026-12-10) | Why |
|---|---|---|---|---|---|---|---|
| 1 | uPlot | npm `uplot` (spelled lowercase; the project writes it "uPlot"/"μPlot") | Leon Sorokin (npm author field; sole npm maintainer and publisher `leeoniya`, matching GitHub `leeoniya/uPlot`) | https://github.com/leeoniya/uPlot | MIT | 1.6.32 (2025-03-14) | Main time-series chart with the band, and row sparklines. Only `dist/uPlot.iife.min.js` (51,081 bytes) and `dist/uPlot.min.css` (1,857 bytes) are needed, vendored into the project; no Node build needed. |

Nothing else is needed: the server is Python's stdlib (`http.server` / `sqlite3` / `json`), and the window is the Edge already on the PC.

**Optional later (approve only if wanted)**

| # | Package | Registry name | Publisher / repo | Official page | Licence | Version | Why |
|---|---|---|---|---|---|---|---|
| 2 | pywebview | PyPI `pywebview` | Roman Sirokov, GitHub `r0x0r/pywebview` | https://pywebview.flowrl.com/ (repo https://github.com/r0x0r/pywebview) | BSD-3-Clause | 6.2.1 (2026-04-15) | Own window instead of an Edge app window. Pulls `pythonnet`, `proxy_tools`, `bottle`, `typing_extensions` on Windows, and each needs its own approval. |
| 3 | Tabulator | npm `tabulator-tables` | author Oli Folkerd, GitHub `tabulator-tables/tabulator`; npm maintainers `rathbomabks`, `notnightbut`, `azmi_bks`, and 6.7.1 was published by "GitHub Actions" (npm registry JSON, 2026-12-10). The maintainer accounts weren't traced to the project, so check them before approving. | https://tabulator.info/ | MIT | 6.7.1 (2026-10-22) | Only if the hand-written virtual table isn't enough (column resize/move, ready `tabulator_midnight` dark CSS). |

**Runner-up stack (NiceGUI), for reference**: PyPI `nicegui` 4.1.0 (Zauberzeug, https://nicegui.io, MIT), which pulls fastapi, uvicorn[standard], python-socketio and more; `nicegui[native]` adds pywebview.

### Gaps
- The Edge `--app=` switch wasn't confirmed from a primary source this run (see Q5). If it doesn't behave, the same page opens in a normal Edge tab, or in pywebview.
- uPlot's slow release cadence (no npm release since 2025-03-14, repo active) is a risk to tell the owner about, not a blocker.
- No mockup was made; the "polished look" comparison is a judgement. The owner's mockup-before-restyle habit suggests a static HTML mockup with uPlot before building.
