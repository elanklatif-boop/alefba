# Reminder links carry the learner's place: the email's link (and the calendar's) opens the lessons and the streak in
# whichever browser it's read in. The lesson is often done inside Instagram's browser and the reminder opened in Safari,
# where nothing is saved, so without this the app would start over.
import json, base64
from playwright.sync_api import sync_playwright
res = []
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
URL = "http://127.0.0.1:8811/"
FREE = {"talks": True, "plans": True, "signedIn": False, "canTalk": True, "kind": None, "plan": None, "left": 3, "free": 3}
def ctx(b, state=None, family=None):
    c = b.new_context(viewport={"width": 390, "height": 844})
    if state is not None:
        seed = "localStorage.setItem('alefba-v3', " + json.dumps(json.dumps(state)) + ");"
        if family: seed += "".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(json.dumps(v))});" for k, v in family.items())
        c.add_init_script("if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); " + seed + " }")
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
    sent = []
    def usage(r):
        try: sent.extend((r.request.post_data_json or {}).get("e", []))
        except Exception: pass
        r.fulfill(status=204, body="")
    c.route("**/api/usage*", usage)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    return c, pg, errs, sent
def decode(code): return json.loads(base64.urlsafe_b64decode(code + "=" * (-len(code) % 4)))
with sync_playwright() as p:
    b = p.chromium.launch()
    # 1. a learner does two lessons on two days (say, inside Instagram's browser)
    c, pg, errs, sent = ctx(b)
    pg.goto(URL); pg.wait_for_timeout(1300); pg.click("#obStart"); pg.wait_for_timeout(500)
    pg.evaluate("finishLesson()"); pg.wait_for_timeout(300); pg.evaluate("closeLesson()")
    pg.evaluate("S.days = [daysAgo(1), todayStr()]; S.best = 2; S.profile.name = 'Sara'; save(); openLesson(nextLesson())"); pg.wait_for_timeout(300)
    pg.evaluate("finishLesson()"); pg.wait_for_timeout(300); pg.evaluate("closeLesson()")
    A = pg.evaluate("({ done: Object.keys(S.done).sort(), next: nextLesson().id, streak: streakDays(), code: resumeCode(), first: S.firstDay, speak: S.speak, order: S.prefs.order })")
    code = A["code"]; o = decode(code)
    check(f"the code is short enough for a link ({len(code)} characters), and only letters, digits, - and _", 40 < len(code) < 700 and all(ch.isalnum() or ch in "-_" for ch in code), code)
    check("it carries the lessons done and the practice days, and no name", o["v"] == 1 and sorted(o["d"].split(".")) == A["done"] and len(o["y"].split(".")) == 2 and "Sara" not in json.dumps(o) and "name" not in o["p"], o)
    check("no page errors (making the code)", not errs, errs); c.close()

    # 2. the email is opened in another browser, where nothing is saved
    c, pg, errs, sent = ctx(b)
    pg.goto(URL + "?ref=email&r=" + code); pg.wait_for_timeout(1500)
    B = pg.evaluate("({ done: Object.keys(S.done).sort(), next: nextLesson().id, streak: streakDays(), ob: !document.getElementById('onboard').hidden, first: S.firstDay, speak: S.speak, order: S.prefs.order, prof: S.profile })")
    check("the lessons are there: the same ones done, the same lesson next, and no welcome screen", B["done"] == A["done"] and B["next"] == A["next"] and not B["ob"], B)
    check("the streak came along (2 days)", B["streak"] == 2 and "2 days streak" in pg.inner_text("#streak"), pg.inner_text("#streak"))
    check("and the learner's level and order", B["speak"] == A["speak"] and B["order"] == A["order"] and B["prof"].get("skipped") is True and "name" not in B["prof"], B["prof"])
    check("it says welcome back, once", "Welcome back! Your lessons and streak came with you." in pg.inner_text("#streakNudge"), pg.inner_text("#streakNudge"))
    check("the address bar is tidied (no code left in it)", "r=" not in pg.url and "ref=" not in pg.url, pg.url)
    check("the main button continues with the next lesson", pg.inner_text("#continueBtn").startswith("Continue:"), pg.inner_text("#continueBtn"))
    pg.wait_for_timeout(4500)
    check("counted: came from the email, the lessons were brought along, and not as someone new", "from_email" in sent and sent.count("resume") == 1 and "new" not in sent and "open" in sent, sent)
    pg.goto(URL + "?ref=email&r=" + code); pg.wait_for_timeout(1500)
    check("opening the same link again changes nothing and isn't counted twice", pg.evaluate("Object.keys(S.done).length") == len(A["done"]) and pg.evaluate("streakDays()") == 2 and "Welcome back" not in (pg.inner_text("#streakNudge") if pg.is_visible("#streakNudge") else ""))
    pg.wait_for_timeout(4500)
    check("(still one resume in the counts)", sent.count("resume") == 1, sent)
    check("no page errors (another browser)", not errs, errs); c.close()

    # 3. the calendar reminder's link does the same
    c, pg, errs, sent = ctx(b)
    pg.goto(URL + "?ref=reminder&r=" + code); pg.wait_for_timeout(1500)
    check("the calendar's link brings the lessons too", pg.evaluate("Object.keys(S.done).sort()") == A["done"] and pg.evaluate("document.getElementById('onboard').hidden"))
    pg.wait_for_timeout(4500)
    check("counted as coming from the calendar", "from_cal" in sent and "resume" in sent, sent)
    c.close()

    # 4. a browser that already has this learner's progress (even further along): only what's missing is added
    mine = {"done": {"a1-1": True, "a1-2": True, "a1-3": True, "a2-1": True}, "items": {}, "days": [], "talks": {}, "prefs": {"lang": "en", "fing": "auto", "order": "letters"}, "log": {}, "speak": 0, "read": 0,
            "profile": {"name": "Sara", "goal": 2, "adult": False, "skipped": True}}
    c, pg, errs, sent = ctx(b, mine)
    pg.goto(URL + "?ref=email&r=" + code); pg.wait_for_timeout(1500)
    M = pg.evaluate("({ done: Object.keys(S.done).sort(), name: S.profile.name, days: S.days.length, ob: !document.getElementById('onboard').hidden })")
    check("what was here stays (the name, the later lessons), and the link's lessons and days are added", set(mine["done"]) <= set(M["done"]) and set(A["done"]) <= set(M["done"]) and M["name"] == "Sara" and M["days"] == 2 and not M["ob"], M)
    pg.wait_for_timeout(4500)
    check("that isn't counted as bringing lessons into an empty browser", "resume" not in sent, sent)
    check("no page errors (merge)", not errs, errs); c.close()

    # 5. a device with two learners: the link doesn't mix one child's lessons into the other's
    fam = {"alefba-family": {"learners": [{"id": "main"}, {"id": "l2"}], "active": "main"}}
    c, pg, errs, sent = ctx(b, mine, fam)
    pg.goto(URL + "?ref=email&r=" + code); pg.wait_for_timeout(1500)
    check("with two learners on the device, nothing is added", pg.evaluate("Object.keys(S.done).sort()") == sorted(mine["done"]) and pg.evaluate("S.days.length") == 0, pg.evaluate("Object.keys(S.done)"))
    c.close()

    # 6. a link that isn't a real code is ignored
    for bad in ("hello", "A" * 60, base64.urlsafe_b64encode(json.dumps({"v": 2, "p": {}}).encode()).decode().rstrip("="), "%3Cscript%3E"):
        c, pg, errs, sent = ctx(b)
        pg.goto(URL + "?r=" + bad); pg.wait_for_timeout(1300)
        check(f"a bad code is ignored: the welcome shows as for anyone new ({bad[:12]})", pg.evaluate("!document.getElementById('onboard').hidden && !S.profile && !Object.keys(S.done).length") and not errs, errs)
        c.close()

    # 7. a code can't smuggle anything odd in: only known fields, in their own shapes
    evil = base64.urlsafe_b64encode(json.dumps({"v": 1, "p": {"skipped": True, "goal": 99, "name": "<img src=x onerror=alert(1)>", "stage": "<b>x</b>", "adult": "yes"}, "d": "a1-1.<script>.a1-2", "y": "zzzzzz.-5.1", "b": 99999999, "s": 42, "e": -3,
                                             "o": {"order": "<x>", "lang": "../../x"}}).encode()).decode().rstrip("=")
    c, pg, errs, sent = ctx(b)
    pg.goto(URL + "?r=" + evil); pg.wait_for_timeout(1300)
    E = pg.evaluate("({ p: S.profile, done: Object.keys(S.done).sort(), days: S.days, best: S.best, speak: S.speak, order: S.prefs.order, lang: S.prefs.lang })")
    check("odd values are dropped or kept in range", E["p"].get("goal") == 2 and "name" not in E["p"] and E["p"].get("adult") is False and "<" not in json.dumps(E) and E["done"] == ["a1-1", "a1-2"] and E["days"] == [] and E["best"] <= 5000 and E["order"] in ("letters", "talk", None) and E["lang"] == "en", E)
    check("no page errors (odd code)", not errs, errs); c.close()
    b.close()
print(f"resume_check: {sum(res)} of {len(res)} passed")
