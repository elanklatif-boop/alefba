# The 3-day challenge: three flames that fill up over the first three days in a row (after a lesson, on the lessons
# page, and on the come-back card), and on day 3 two prizes: a certificate with the learner's name in Persian (made on
# the device) and one bonus conversation for a family that signs in (asked of the server, once).
import json
from playwright.sync_api import sync_playwright
res = []
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
URL = "http://127.0.0.1:8811/"
OUT = {"talks": True, "plans": True, "signedIn": False, "canTalk": True, "kind": None, "plan": None, "left": 3, "free": 3}
IN = {"talks": True, "plans": True, "signedIn": True, "email": "m…@example.com", "canTalk": False, "kind": "free", "plan": None, "left": 0, "free": 3, "bonus": False, "prices": {"basic": "$4.99", "unlimited": "$6.49", "yearly": "$39"}}
def st(days, done=None, best=0, extra=None):
    s = {"done": done or {"a1-1": True}, "items": {}, "days": days, "talks": {}, "prefs": {"lang": "en", "fing": "auto", "order": "letters", "comebackAsked": True, "remindAsked": True, "installAsked": True}, "log": {}, "speak": 0, "read": 0, "best": best,
         "profile": {"name": "Sara", "goal": 2, "adult": False, "speakSelf": 0, "readSelf": 0, "reasons": []}}
    s.update(extra or {}); return s
calls = []
def page(b, state, me=OUT, name_status=200, days_js=None):
    c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    # the days are filled in on the page (yesterday, the day before), so the test works on any date
    fill = f"const s = JSON.parse(localStorage.getItem('alefba-v3')); const ago = n => {{ const d = new Date(); d.setDate(d.getDate() - n); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }}; s.days = {json.dumps(days_js or [])}.map(ago); localStorage.setItem('alefba-v3', JSON.stringify(s));"
    c.add_init_script("if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); localStorage.setItem('alefba-v3', " + json.dumps(json.dumps(state)) + "); " + fill + " }")
    acct = {"v": dict(me)}
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(acct["v"])))
    def api(r):
        path = r.request.url.split("/api/")[1].split("?")[0]
        body = r.request.post_data_json if r.request.post_data else None
        calls.append((path, body))
        if path == "name": return r.fulfill(status=name_status, content_type="application/json", body=json.dumps({"name": body["name"], "fa": "سارا", "alt": None} if name_status == 200 else {"error": "server_error"}))
        if path == "bonus":
            if not acct["v"].get("signedIn"): return r.fulfill(status=401, content_type="application/json", body='{"error":"sign_in"}')
            acct["v"] = {**acct["v"], "left": 1, "canTalk": True, "free": 4, "bonus": True}
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "added": 1, "account": acct["v"]}))
        return r.fulfill(status=200, content_type="application/json", body='{"ok":true}')
    for pat in ("**/api/name", "**/api/bonus", "**/api/usage", "**/api/nudge**", "**/api/sync**"): c.route(pat, api)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    pg.goto(URL); pg.wait_for_timeout(1300)
    return c, pg, errs
def finish(pg): pg.evaluate("openLesson(nextLesson())"); pg.wait_for_timeout(300); pg.evaluate("finishLesson()"); pg.wait_for_timeout(500)
def counted(name): return sum((x[1] or {}).get("e", []).count(name) for x in calls if x[0] == "usage")
with sync_playwright() as p:
    b = p.chromium.launch()
    # day 2: practised yesterday, a lesson today
    c, pg, errs = page(b, st([]), days_js=[1])
    strip = pg.inner_text("#ch3Strip") if pg.is_visible("#ch3Strip") else ""
    check("the lessons page, before today's lesson: day 2 of 3 is today, with 1 flame lit", "3-day challenge: day 2 of 3 is today" in strip and pg.locator("#ch3Strip .ch3-flames i.on").count() == 1 and pg.locator("#ch3Strip .ch3-flames i").count() == 3, strip)
    check("and the plain streak line doesn't say the same thing twice", not pg.is_visible("#streakNudge") or "keeps your" not in pg.inner_text("#streakNudge"))
    finish(pg)
    t = pg.inner_text("#ch3Card") if pg.is_visible("#ch3Card") else ""
    check("after the lesson: day 2 of 3 done, 2 flames, and what one more day unlocks", "3-day challenge: day 2 of 3 done" in t and "One more day in a row unlocks a certificate with your name in Persian and a bonus conversation" in t and pg.locator("#ch3Card .ch3-flames i.on").count() == 2, t)
    check("no prizes yet", not pg.locator("#ch3Cert").count() and pg.evaluate("!S.ch3"))
    pg.locator("#ch3Card").scroll_into_view_if_needed(); pg.screenshot(path="ch3_day2.png")
    pg.evaluate("closeLesson()"); pg.wait_for_timeout(300)
    check("back on the lessons page: day 2 of 3 done, come back tomorrow", "day 2 of 3 done. Come back tomorrow!" in pg.inner_text("#ch3Strip") and pg.locator("#ch3Strip .ch3-flames i.on").count() == 2, pg.inner_text("#ch3Strip"))
    finish(pg)
    check("a second lesson the same day doesn't show the card again", not pg.locator("#ch3Card").count())
    check("no page errors (day 2)", not errs, errs); c.close()

    # day 3: the challenge is won
    calls.clear()
    c, pg, errs = page(b, st([], {"a1-1": True, "a1-2": True}), days_js=[2, 1])
    finish(pg)
    t = pg.inner_text("#ch3Card") if pg.is_visible("#ch3Card") else ""
    check("day 3: all three flames, You did it, and both prizes", "3 days in a row. You did it!" in t and pg.locator("#ch3Card .ch3-flames i.on").count() == 3 and pg.is_visible("#ch3Cert") and pg.is_visible("#ch3BonusBtn"), t)
    check("it's remembered as won", pg.evaluate("!!(S.ch3 && S.ch3.won === todayStr())"))
    pg.locator("#ch3Card").scroll_into_view_if_needed(); pg.screenshot(path="ch3_won.png")
    # the certificate
    pg.click("#ch3Cert"); pg.wait_for_timeout(400)
    check("Make my certificate opens a sheet, with the learner's name filled in", pg.is_visible("#certSheet") and pg.input_value("#certName") == "Sara" and not pg.is_visible("#certImg"))
    pg.click("#certMake"); pg.wait_for_timeout(1200)
    check("it asks only for the name in Persian", any(x[0] == "name" and x[1] == {"name": "Sara"} for x in calls), [x for x in calls if x[0] == "name"])
    check("and makes the picture, with ways to share and print it", pg.is_visible("#certImg") and pg.get_attribute("#certImg", "src").startswith("data:image/png") and "Sara" in pg.get_attribute("#certImg", "alt") and pg.is_visible("#certShare") and pg.is_visible("#certPrint"))
    px = pg.evaluate("(async () => { const im = document.getElementById('certImg'); await im.decode(); const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(200, 640, 680, 120).data; let dark = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 90 && d[i + 1] < 90 && d[i + 2] < 110) dark++; return { w: im.naturalWidth, h: im.naturalHeight, dark }; })()")
    check(f"the picture is 1080 by 1350 and the name is drawn in it ({px})", px["w"] == 1080 and px["h"] == 1350 and px["dark"] > 800, px)
    pg.locator("#certImg").scroll_into_view_if_needed(); pg.screenshot(path="ch3_cert.png")
    pg.evaluate("window.__printed = 0; window.print = () => { window.__printed++; }; 0"); pg.click("#certPrint"); pg.wait_for_timeout(1800)
    check("Print it puts the certificate on its own page and prints", pg.evaluate("window.__printed") == 1 and pg.locator("#printSheets .cert-page img").count() == 1)
    pg.click("#certClose"); pg.wait_for_timeout(300)
    # the bonus conversation: signed out, it asks to sign in first
    pg.click("#ch3BonusBtn"); pg.wait_for_timeout(500)
    check("the bonus conversation, signed out: it explains and opens the sign-in", pg.is_visible("#signInSheet") and "signs in first" in pg.inner_text("#ch3BonusMsg") and not any(x[0] == "bonus" for x in calls), pg.inner_text("#ch3BonusMsg"))
    pg.wait_for_timeout(4500)
    check("counted: reached day 3, a certificate made, the bonus tapped", counted("ch3_won") == 1 and counted("cert_made") == 1 and counted("bonus_tap") == 1 and counted("bonus_got") == 0, [x for x in calls if x[0] == "usage"])
    check("no page errors (day 3)", not errs, errs); c.close()

    # the next day: the card doesn't pop up again, but the prizes are kept in the Review tab
    calls.clear()
    c, pg, errs = page(b, st([], {"a1-1": True, "a1-2": True, "a1-3": True}, best=3, extra={"ch3": {"won": "2026-01-01"}}), me=IN, days_js=[3, 2, 1])
    check("once it's won, the lessons page no longer shows the challenge", not pg.is_visible("#ch3Strip"))
    finish(pg)
    check("and no challenge card after a lesson", not pg.locator("#ch3Card").count())
    pg.evaluate("closeLesson(); showView('review')"); pg.wait_for_timeout(400)
    check("the prizes are in the Review tab", pg.is_visible("#ch3Review") and pg.is_visible("#ch3rCert") and pg.is_visible("#ch3rBonusBtn"))
    # signed in: one tap adds the conversation
    pg.click("#ch3rBonusBtn"); pg.wait_for_timeout(700)
    check("signed in: it asks the server for the bonus conversation, for the challenge", any(x[0] == "bonus" and x[1] == {"why": "streak3"} for x in calls), [x for x in calls if x[0] == "bonus"])
    msg = pg.inner_text("#ch3Review")
    check("and says it's added, with what's left and a way to the conversations", "Your bonus conversation is added: 1 free talk left." in msg and pg.is_visible("#ch3rTalkGo") and not pg.is_visible("#ch3rBonusBtn") and pg.evaluate("S.ch3.talk === true"), msg)
    pg.click("#ch3rTalkGo"); pg.wait_for_timeout(400)
    check("Open the conversations goes to the Talk tab", pg.evaluate("!document.getElementById('view-talk').hidden"))
    pg.wait_for_timeout(4500)
    check("counted: tapped, and added", counted("bonus_tap") == 1 and counted("bonus_got") == 1)
    check("no page errors (signed in)", not errs, errs); c.close()

    # someone whose best was already 3 or more before the challenge existed gets the prizes at their next lesson
    c, pg, errs = page(b, st([], best=12), days_js=[9])
    finish(pg)
    check("an earlier 3-day streak counts: the prizes come at the next lesson", pg.is_visible("#ch3Card") and "You did it" in pg.inner_text("#ch3Card") and pg.is_visible("#ch3Cert"))
    c.close()

    # the streak broke before day 3: the challenge starts again
    c, pg, errs = page(b, st([]), days_js=[4])
    strip = pg.inner_text("#ch3Strip") if pg.is_visible("#ch3Strip") else ""
    check("after a missed day the challenge starts again: 0 flames, today can be day 1", "practise 3 days in a row to unlock a certificate" in strip and "Today can be day 1" in strip and pg.locator("#ch3Strip .ch3-flames i.on").count() == 0, strip)
    finish(pg)
    check("and the lesson makes it day 1 of 3", "day 1 of 3 done" in pg.inner_text("#ch3Card") and "Two more days in a row unlock" in pg.inner_text("#ch3Card"), pg.inner_text("#ch3Card"))
    c.close()

    # the name in Persian isn't available (offline, or the service is busy): the certificate is still made
    calls.clear()
    c, pg, errs = page(b, st([], best=3, extra={"ch3": {"won": "2026-01-01"}}), name_status=502, days_js=[1])
    pg.evaluate("openCertificate()"); pg.wait_for_timeout(300); pg.fill("#certName", "Sara"); pg.press("#certName", "Enter"); pg.wait_for_timeout(1200)
    check("without the Persian spelling the certificate is still made, and it says so", pg.is_visible("#certImg") and "as you typed it" in pg.inner_text("#certMsg") and pg.is_visible("#certSheet"), pg.inner_text("#certMsg"))
    check("no page errors (no Persian name)", not errs, errs); c.close()

    # a new learner sees nothing about it before their first lesson, and a little one never does
    c, pg, errs = page(b, st([], {}), days_js=[])
    check("before the first lesson ever: no challenge strip", not pg.is_visible("#ch3Strip"))
    c.close()
    little = st([], extra={"profile": {"name": "Mina", "adult": False, "little": True, "goal": 1}})
    c, pg, errs = page(b, little, days_js=[2, 1])
    check("little ones (3 to 6) don't get the challenge", not pg.is_visible("#ch3Strip") and pg.evaluate("ch3Card() === null"))
    check("no page errors (little)", not errs, errs); c.close()
    b.close()
print(f"challenge_check: {sum(res)} of {len(res)} passed")
