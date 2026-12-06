# Security policy
Backtest Pro is a local, single-user tool and is not designed to be exposed to the internet. It binds to 127.0.0.1, validates and size-limits uploads (300 MB), parses CSVs with pandas only, escapes user text, and serves a strict Content-Security-Policy.
Known limits: no authentication, no CSRF protection, no CSV export (so no formula-injection surface yet; escape cells beginning with `= + - @` if you add one). Report vulnerabilities privately to the maintainer via a GitHub security advisory.
