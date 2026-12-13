# The whole way round, with the real server code (and a pretend email service): a first lesson, the email typed into the
# "Save your streak" card, three emails booked, and the link in the email opening the lessons and the streak in another
# browser. Needs: MAIL=1 node tests/server/serve_local.mjs 8840
import json, re, urllib.request
from playwright.sync_api import sync_playwright
res = []
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
URL = "http://127.0.0.1:8840/"
get = urllib.request.build_opener(urllib.request.ProxyHandler({})).open   # this computer, never through a proxy
emails = lambda: json.loads(get(URL + "__emails").read())
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={"width": 390, "height": 844})
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    pg.goto(URL); pg.wait_for_timeout(1500); pg.click("#obStart"); pg.wait_for_timeout(500)
    pg.evaluate("finishLesson()"); pg.wait_for_timeout(600)
    check("after the first lesson, the card with the email box", pg.is_visible("#comebackCard") and pg.is_visible("#nudgeEmail"))
    pg.fill("#nudgeEmail", "mum@example.com"); pg.check("#nudgeAgree"); pg.click("#nudgeGo"); pg.wait_for_timeout(2500)
    check("it says it's saved", pg.is_visible("#nudgeDone") and "Saved!" in pg.inner_text("#comebackCard"), pg.inner_text("#comebackCard"))
    A = pg.evaluate("({ done: Object.keys(S.done).sort(), next: nextLesson().id, streak: streakDays() })")
    ms = [m for m in emails() if m["to"] == ["mum@example.com"] and not m.get("canceled")]
    check("three emails are booked", len(ms) == 3, [m["subject"] for m in ms])
    link = re.search(r"http://127\.0\.0\.1:8840/\?ref=email&r=[A-Za-z0-9_-]+", ms[0]["text"])
    check("the first one has a link that carries the place", bool(link), ms[0]["text"])
    check("no page errors (first browser)", not errs, errs); c.close()
    # the email is opened somewhere else
    c = b.new_context(viewport={"width": 390, "height": 844})
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    pg.goto(link.group(0)); pg.wait_for_timeout(1800)
    B = pg.evaluate("({ done: Object.keys(S.done).sort(), next: nextLesson().id, streak: streakDays(), ob: !document.getElementById('onboard').hidden })")
    check("in another browser, the email's link opens the same lessons and the streak, with no welcome screen", B["done"] == A["done"] and B["next"] == A["next"] and B["streak"] == A["streak"] == 1 and not B["ob"], (A, B))
    check("and the lessons page says welcome back", "Welcome back!" in pg.inner_text("#streakNudge"), pg.inner_text("#streakNudge"))
    # the calendar file from the server carries it too
    href = pg.evaluate("(() => { const c = comebackCard(nextLesson()); return [...c.querySelectorAll('a')].map(a => a.getAttribute('href')).find(h => h && h.includes('reminder.ics')); })()")
    ics = get(href if href.startswith("http") else "http://127.0.0.1:8840" + href).read().decode().replace("\r\n ", "")
    check("the calendar file's link carries the place as well", re.search(r"URL:http://127\.0\.0\.1:8840/\?ref=reminder&r=[A-Za-z0-9_-]{40,}", ics), ics)
    check("no page errors (second browser)", not errs, errs); c.close(); b.close()
print(f"resume_e2e_check: {sum(res)} of {len(res)} passed")
