# Contributing
1. Fork, create a branch, run the app (see README) and make your change.
2. Add or update tests: `python -m pytest tests` and `node tests/settings_harness.js` must pass.
3. Keep it dependency-light: no new runtime dependencies without discussion; no `eval`, no `innerHTML` with unescaped user text (use `esc()`).
4. Open a pull request describing what changed and how you tested it. Never commit datasets, secrets or personal files (`data/` is git-ignored).
