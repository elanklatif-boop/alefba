# After one of the first lessons the big button goes on into the next lesson ("Keep going"), so the finish screen also
# has a small "See all lessons" link back to the list, to see everything. It's counted (see_all). Later, when the big
# button already says "Back to lessons", the link isn't there.
import json
from playwright.sync_api import sync_playwright
FREE = {"talks": True, "plans": True, "signedIn": False, "canTalk": True, "kind": None, "plan": None, "left": 3, "free": 3}
res = []
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
def finish(pg):
    for _ in range(200):
        e = pg.evaluate("(() => { const e = current(); return e && { type: e.type, answer: e.answer, n: e.pairs ? e.pairs.length : 0 }; })()")
        if not e: break
        t = e["type"]
        if t == "choice": pg.click(f"#opt-{e['answer']}")
        elif t == "match":
            for i in range(e["n"]): pg.click(f"#exBox .mitem[data-side='l'][data-i='{i}']"); pg.click(f"#exBox .mitem[data-side='r'][data-i='{i}']")
        elif t == "trace": pg.click("#traceSkip"); pg.wait_for_timeout(60); continue
        elif pg.is_visible("#idkBtn"): pg.click("#idkBtn")
        pg.wait_for_timeout(50)
        if pg.is_visible("#mainBtn") and pg.is_enabled("#mainBtn"): pg.click("#mainBtn")
        elif pg.is_visible("#skipBtn"): pg.click("#skipBtn")
        pg.wait_for_timeout(70)
    return pg.evaluate("!R || !!R.finish")
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 390, "height": 844}); sent = []
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
    def got(r):
        try: sent.extend(json.loads(r.request.post_data or "{}").get("e", []))
        except Exception: pass
        r.fulfill(status=200, body="{}")
    c.route("**/api/usage", got)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    pg.goto("http://127.0.0.1:8811/"); pg.wait_for_timeout(1500)
    pg.click("text=Start learning"); pg.wait_for_timeout(600)
    check("the first lesson finishes", finish(pg))
    if pg.is_visible("#comebackNo"): pg.click("#comebackNo")
    check("the big button goes on into the next lesson", "Keep going" in pg.inner_text("#mainBtn"), pg.inner_text("#mainBtn"))
    check("and a See all lessons link is there, in the bottom bar under the big button (no scrolling needed)", pg.is_visible("#seeAllLessons") and pg.evaluate("document.getElementById('seeAllLessons').closest('.ov-foot') !== null") and pg.evaluate("(() => { const r = document.getElementById('seeAllLessons').getBoundingClientRect(); return r.bottom <= innerHeight && r.top >= 0; })()"))
    # lesson 2 (Keep going): the link is there too, even with Who's learning? making the screen long
    pg.wait_for_timeout(900); pg.click("#mainBtn"); pg.wait_for_timeout(700); finish(pg); pg.wait_for_timeout(300)
    check("after lesson 2 too, visible without scrolling", "Keep going" in pg.inner_text("#mainBtn") and pg.is_visible("#seeAllLessons") and pg.evaluate("(() => { const r = document.getElementById('seeAllLessons').getBoundingClientRect(); return r.bottom <= innerHeight && r.top >= 0; })()"), pg.inner_text("#mainBtn"))
    pg.click("#seeAllLessons"); pg.wait_for_timeout(700)
    check("it closes the lesson and shows the list of lessons", pg.evaluate("!R") and pg.is_visible("#view-lessons"), pg.evaluate("[...document.querySelectorAll('[id^=view-]')].filter(v => !v.hidden).map(v => v.id)"))
    pg.wait_for_timeout(1500)
    check("it's counted (see_all)", "see_all" in sent, sent)
    # later on, the big button already goes back to the list: no extra link
    pg.evaluate("for (const l of LESSONS.slice(0, 6)) S.done[l.id] = true; save()")
    pg.evaluate("startLesson(LESSONS[6])"); pg.wait_for_timeout(300)
    check("not shown during a lesson", not pg.is_visible("#seeAllLessons"))
    finish(pg)
    check("after the first few lessons, no link (the big button says Back to lessons)", "Back to lessons" in pg.inner_text("#mainBtn") and not pg.is_visible("#seeAllLessons"), pg.inner_text("#mainBtn"))
    check("no page errors", not errs, errs)
    b.close()
print(f"{sum(res)}/{len(res)}")
raise SystemExit(0 if all(res) else 1)
