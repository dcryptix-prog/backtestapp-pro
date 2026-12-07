# Backtest Pro

A local, offline manual forex backtesting workstation: import your own OHLC CSV, replay candles, mark sessions, draw, simulate trades.
Python (Flask + pandas) serves one page; charts use a vendored copy of [TradingView Lightweight Charts](https://github.com/tradingview/lightweight-charts) (Apache-2.0). No accounts, no paid APIs.

## Run
```
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py        # http://127.0.0.1:5000
```
Tests: `pip install pytest && python -m pytest tests && node tests/settings_harness.js`

## CSV format
Header row with Date, Time (or one combined timestamp/datetime column), Open, High, Low, Close; Volume optional. Separator is auto-detected.
Set "Data timezone" to the UTC offset your file was exported in. Rows with invalid numbers or High < Low are skipped; duplicate timestamps keep the last row; gaps are counted. The import summary shows all counts. 

if you dont know how to download csv data watch this video : https://youtu.be/YYErUpX-VUA

## Pages (each is its own URL, template and script)
| URL | Template | Script | What it does |
|---|---|---|---|
| `/` | `templates/home.html` | `static/js/home.js` | welcome dashboard: stats, quick-start checklist, recent datasets and trades |
| `/workspace` | `templates/workspace.html` | `static/js/workspace.js` | chart, replay, drawings, simulated trades |
| `/data` | `templates/data.html` | `static/js/data.js` | import, load, delete datasets (file, symbol, timeframe, range, candles, size, date) |
| `/journal` | `templates/journal.html` | `static/js/journal.js` | search/filter/sort trades, edit setup, notes, mistakes, chart snapshots |
| `/analytics` | `templates/analytics.html` | `static/js/analytics.js` | P&L, profit factor, R, drawdown, equity curve, breakdowns by session/instrument/side/setup |
| `/settings` | `templates/settings.html` | `static/js/settings.js` | every chart, session, drawing and trade element has its own checkbox; trading, replay, shortcuts |

Shared: `templates/base.html` (collapsible sidebar, header, import dialog), `static/css/app.css` (design tokens + motion), `static/js/common.js` (settings model, timezone helpers, stats, page transitions).
Theme: white surfaces with a blue accent (tokens at the top of `static/css/app.css`). Motion: animated sidebar highlight and collapse, page fade/slide on every navigation, staggered table rows and stat cards, count-up numbers, drawn-in equity curve, dialog/panel pop-ins. All of it is disabled automatically if your OS asks for reduced motion.

## Features
Candles + 19 timeframes (1m, 2m, 3m, 4m, 5m, 10m, 15m, 30m, 45m, 1H, 2H, 3H, 4H, 6H, 8H, 12H, 1D, 1W, 1M) built from the uploaded base timeframe, plus volume, SMA, EMA and Bollinger Bands, log scale, zoom in/out/reset, chart screenshot export · aggregation from the uploaded base timeframe (nothing fabricated) · IANA-timezone chart axis (default Asia/Kolkata) · sessions with per-element visibility, colors, times and timezone (DST via `Intl`) · trend, horizontal, vertical, ray, rectangle, price range, Fibonacci, text, arrow, brush, long/short position tools with select/move/resize/lock/opacity/line style/undo/redo · candle replay (future candles hidden) · simulated trades: risk in $ or % of balance, draggable SL/TP, break-even, partial close, manual exit · Reset chart view.
Settings persist in `localStorage`; datasets, drawings and trades persist per dataset in `data/`.

Shortcuts: ←/→ step bar · Space play/pause · Esc cursor · Del delete drawing · Ctrl+Z / Ctrl+Y undo/redo · H hide drawings.

## Contributing
Set your repository URL with the `BTP_REPO_URL` environment variable (used by the Contribute buttons, footer and issue links), e.g. `BTP_REPO_URL=https://github.com/you/backtest-pro python app.py`. See `CONTRIBUTING.md`.

## Tests
`python -m pytest tests` (CSV parsing, validation, storage API) · `node tests/settings_harness.js` (visibility independence, DST, stats, journal) · `python tests/e2e_browser.py` (real Chromium: all pages, import, timeframe, trade, settings persistence, refresh persistence, console errors; needs `pip install playwright && playwright install chromium`).

## Known limitations / roadmap
JSON files on disk instead of IndexedDB (needs the local server) · one pip size for all instruments · P&L = risk ÷ stop distance, so non-USD-quoted pairs are approximate · vanilla JS, no TypeScript/React build step, no browser E2E tests · position-tool and trade overlays use canvas, not chart primitives · no CSV export yet · aggregation buckets are UTC-aligned · CSP forbids inline scripts, but hosting beyond localhost is not hardened. Uploaded files are parsed by pandas only, never executed; user text is HTML-escaped.
No license is included yet — pick one (MIT, Apache-2.0, GPL-3.0) before publishing.
