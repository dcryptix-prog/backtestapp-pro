"""Optional browser test (pip install playwright && playwright install chromium). Run with the server stopped: python tests/e2e_browser.py"""
import datetime, os, random, shutil, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
work = tempfile.mkdtemp()
shutil.copytree(root, work + "/app", ignore=shutil.ignore_patterns("data", "__pycache__", ".git"))
rows, p, t = ["Date,Time,Open,High,Low,Close,Volume"], 1.1, datetime.datetime(2024, 1, 1)
for i in range(3000):
    a = p; c = a + (random.random() - .5) * .0012; h = max(a, c) + random.random() * .0004; l = min(a, c) - random.random() * .0004
    d = t + datetime.timedelta(minutes=5 * i); rows.append(f"{d:%Y-%m-%d},{d:%H:%M:%S},{a:.5f},{h:.5f},{l:.5f},{c:.5f},10"); p = c
csv = work + "/t.csv"; open(csv, "w").write("\n".join(rows))
srv = subprocess.Popen([sys.executable, "app.py"], cwd=work + "/app", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(2)
errs, fails = [], []
def check(cond, msg):
    print("ok  " if cond else "FAIL", msg); cond or fails.append(msg)
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 1500, "height": 850})
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        for path, key in [("/", "home"), ("/workspace", "workspace"), ("/data", "data"), ("/journal", "journal"), ("/analytics", "analytics"), ("/settings", "settings")]:
            r = pg.goto("http://127.0.0.1:5000" + path); pg.wait_for_timeout(300)
            check(r.status == 200 and pg.get_attribute("#nav a.on", "href") == path, f"{path} is its own page with active nav")
        pg.goto("http://127.0.0.1:5000/"); pg.click("[data-imp]"); pg.set_input_files("#fi", csv); pg.click("#up"); pg.wait_for_url("**/workspace"); pg.wait_for_timeout(1500)
        check("EURUSD" in pg.inner_text("#symn") or "t" in pg.inner_text("#symn"), "import loads the chart")
        pg.click('#tfb button[data-tf="60"]'); pg.wait_for_timeout(300); check(pg.get_attribute('#tfb button[data-tf="60"]', "class") == "on", "timeframe switch")
        pg.click("#tfmore"); pg.click('#tfm button[data-tf="10"]'); pg.wait_for_timeout(300)
        check("10m" in pg.inner_text("#tfmore"), "menu timeframe is active")
        pg.click("#zi"); pg.click("#zo"); pg.click("#zr"); pg.wait_for_timeout(200)
        pg.click("#indb"); pg.check("input[data-i='sma.on']"); pg.check("input[data-i='bb.on']"); pg.wait_for_timeout(300)
        check(pg.evaluate("S.indicators.sma.on&&S.indicators.bb.on"), "indicators toggle (SMA + Bollinger) and volume renders without errors")
        pg.click('#tfb button[data-tf="60"]'); pg.wait_for_timeout(300)
        pg.click("#buy"); pg.wait_for_timeout(200); check("open" in pg.inner_text("#bot"), "trade opens")
        pg.click("#nav a[href='/settings']"); pg.wait_for_url("**/settings"); pg.wait_for_timeout(400)
        pg.click("summary:has-text('ASIA')"); pg.check("input[data-p='sessions.0.high.on']"); pg.wait_for_timeout(200)
        pg.click("#nav a[href='/workspace']"); pg.wait_for_url("**/workspace"); pg.wait_for_timeout(1500)
        check(pg.evaluate("S.sessions[0].high.on") is True, "setting persists into the workspace")
        pg.reload(); pg.wait_for_timeout(1200)
        check("open" in pg.inner_text("#bot"), "trade persists after refresh")
        pg.click("#nav a[href='/analytics']"); pg.wait_for_url("**/analytics"); pg.wait_for_timeout(500)
        check("No closed trades" in pg.inner_text("#anwrap"), "analytics empty state")
        pg.click("#nav a[href='/']"); pg.wait_for_url("http://127.0.0.1:5000/"); pg.wait_for_timeout(700)
        check("3,000" in pg.inner_text("#rd") and "Good" in pg.inner_text("#hello"), "landing dashboard shows recent dataset")
        check(pg.locator("a:has-text('Contribute')").count() >= 3 and pg.is_visible("#ft"), "contribute links and footer present")
        pg.click("#collapse"); pg.wait_for_timeout(450); check(pg.evaluate("document.getElementById('side').offsetWidth") < 90, "sidebar collapses to icons")
        pg.click("#nav a[href='/data']"); pg.wait_for_url("**/data"); pg.wait_for_timeout(500)
        check("3,000" in pg.inner_text("#dtab"), "data manager lists the dataset")
        b.close()
finally:
    srv.terminate(); shutil.rmtree(work, ignore_errors=True)
check(not errs, "no browser console errors" + (": " + "; ".join(errs[:3]) if errs else ""))
sys.exit(1 if fails else 0)
