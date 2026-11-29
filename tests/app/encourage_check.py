# Keeping people going: 3 right answers in a row is said ("3 in a row! 🔥"), a wrong one starts the count again, and
# on the "read it yourself" card the Hear it button sits centred under Say it / Means with a gap (it was flush, left).
import json, sys
from playwright.sync_api import sync_playwright
OK = []
def check(n, ok, x=""): OK.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
FREE = {"talks": True, "plans": True, "signedIn": False, "canTalk": True, "left": 3, "free": 3}
with sync_playwright() as p:
    ST = {"done": {}, "items": {}, "days": [], "talks": {}, "prefs": {"lang": "en", "fing": "auto"}, "log": {}, "speak": 1, "read": 1,
          "profile": {"name": "Sara", "goal": 2, "adult": True, "speakSelf": 1, "readSelf": 1, "reasons": []}}
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1280, "height": 800}, color_scheme="dark")
    c.add_init_script("localStorage.setItem('alefba-v3', " + json.dumps(json.dumps(ST)) + ")")
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto("http://127.0.0.1:8811/?nostats"); pg.wait_for_timeout(1200)
    pg.evaluate("document.querySelectorAll('.sheet-wrap').forEach(x => x.hidden = true)")
    # five questions in a row, all "which letter do you hear?"
    pg.evaluate("startLesson({ id: 'x', title: 'x', practice: true }, LETTERS.slice(0, 6).map(L => exHearLetter(L, LETTERS.slice(0, 6))))"); pg.wait_for_timeout(300)
    heads = []
    for i, right in enumerate([True, True, True, False, True]):
        a = pg.evaluate("current().answer"); n = len(pg.evaluate("current().options"))
        pg.click(f"#opt-{a if right else (a + 1) % n}"); pg.wait_for_timeout(150)
        heads.append(pg.inner_text("#feedback strong")); pg.click("#mainBtn"); pg.wait_for_timeout(200)
    check("the 3rd right answer in a row is said: 3 in a row! 🔥", heads[2] == "3 in a row! 🔥", heads)
    check("the 1st and 2nd get the usual praise", "in a row" not in heads[0] and "in a row" not in heads[1], heads)
    check("a wrong answer starts the count again", heads[3].startswith("Not quite") and "in a row" not in heads[4], heads)
    # the read-it-yourself card's answer
    pg.evaluate("closeLesson()"); pg.wait_for_timeout(200)
    pg.evaluate("startLesson({ id: 'y', title: 'y', practice: true }, [{ type: 'readWord', W: WORDS.find(W => W.fa === 'آب'), audio: wordAudio(WORDS.find(W => W.fa === 'آب')) }])"); pg.wait_for_timeout(300)
    pg.click("#mainBtn"); pg.wait_for_timeout(500)
    r = pg.evaluate("""(() => { const f = document.querySelector('.read-answer .facts').getBoundingClientRect(), b = document.querySelector('.read-answer .play').getBoundingClientRect();
      return { gap: Math.round(b.top - f.bottom), mid: Math.round(b.left + b.width / 2 - (f.left + f.width / 2)) }; })()""")
    check(f"Hear it sits under Say it / Means with a gap, centred ({r})", r["gap"] >= 10 and abs(r["mid"]) <= 2, r)
    check("no page errors", not errs, errs)
    b.close()
print(f"{sum(OK)}/{len(OK)}"); sys.exit(0 if all(OK) else 1)
