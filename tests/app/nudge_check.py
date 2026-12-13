# The reminder emails in the app: the email box is right on the "Save your streak" card after the first lesson; it books up to
# 3 emails with a link that carries the learner's place, each later lesson moves them, Settings shows it and can stop it, and a
# visit from the email is counted.
import json
from playwright.sync_api import sync_playwright
res=[]
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
URL="http://127.0.0.1:8811/"
FREE = {"talks": True, "plans": True, "signedIn": False, "canTalk": True, "kind": None, "plan": None, "left": 3, "free": 3}
def st(done=None, adult=False):
    return {"done": done or {}, "items": {}, "days": [], "talks": {}, "prefs": {"lang": "en", "fing": "auto", "order": "letters"}, "log": {}, "speak": 1, "read": 1,
            "profile": {"name": "Sara", "goal": 2, "adult": adult, "speakSelf": 1, "readSelf": 1, "reasons": []}}
calls=[]
def page(b, state, url=URL, start_status=200):
    c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    c.add_init_script("if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); localStorage.setItem('alefba-v3', " + json.dumps(json.dumps(state)) + ") }")
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
    def api(r):
        p = r.request.url.split("/api/")[1].split("?")[0]
        body = r.request.post_data_json if r.request.post_data else None
        calls.append((p, body))
        if p == "nudge/start": return r.fulfill(status=start_status, content_type="application/json", body=json.dumps({"ok": True, "token": "T" * 43} if start_status == 200 else {"error": "too_many"}))
        return r.fulfill(status=200, content_type="application/json", body='{"ok":true}')
    c.route("**/api/nudge**", api); c.route("**/api/usage", api)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x))); pg.goto(url); pg.wait_for_timeout(1300); return c, pg, errs
def finish_first(pg):
    pg.evaluate("openLesson(nextLesson())"); pg.wait_for_timeout(300); pg.evaluate("finishLesson()"); pg.wait_for_timeout(400)
def open_email(pg):   # the email form is already showing on the come-back card
    pg.wait_for_timeout(100)
with sync_playwright() as p:
    b = p.chromium.launch()
    c, pg, errs = page(b, st())
    finish_first(pg)
    check("after the first lesson: what's next, with its letters", pg.is_visible("#upNext") and pg.locator("#upNext .up-glyphs").count() <= 1)
    check("and the come-back card, with the email box already showing (no extra tap)", pg.is_visible("#comebackCard") and pg.is_visible("#nudgeCard") and pg.is_visible("#nudgeEmail") and pg.inner_text("#nudgeGo") == "Save my streak")
    open_email(pg)
    card = pg.inner_text("#comebackCard")
    check("the offer, for a grown-up: save their streak, and honest about how many emails", "Grown-ups: save their streak" in card and "parent or guardian" in card and "At most 3 short emails" in card and "day 3 and day 7" in card and pg.get_attribute("#nudgeEmail", "placeholder") == "A grown-up's email", card)
    pg.locator("#nudgeCard").scroll_into_view_if_needed(); pg.screenshot(path="nudge/card_child.png")
    pg.click("#nudgeGo"); pg.wait_for_timeout(200)
    check("no address: it asks for one", "doesn't look right" in pg.inner_text("#nudgeCard"))
    pg.fill("#nudgeEmail", "mum@example.com"); pg.press("#nudgeEmail", "Enter"); pg.wait_for_timeout(200)
    check("Enter in the box works like the button", "tick the box" in pg.inner_text("#nudgeCard") and not any(x[0] == "nudge/start" for x in calls))
    pg.fill("#nudgeEmail", "mum@example.com"); pg.click("#nudgeGo"); pg.wait_for_timeout(200)
    check("the box not ticked: it asks", "tick the box" in pg.inner_text("#nudgeCard") and not any(x[0] == "nudge/start" for x in calls))
    pg.check("#nudgeAgree"); pg.click("#nudgeGo"); pg.wait_for_timeout(500)
    start = [x for x in calls if x[0] == "nudge/start"]
    check(f"it books the emails, saying what's next ({start[-1][1] if start else None})", start and start[-1][1]["email"] == "mum@example.com" and start[-1][1]["agree"] is True and start[-1][1]["next"]["t"])
    check("it asks for up to 3 emails, and sends the learner's place for the link", start and start[-1][1].get("seq") == 3 and len(start[-1][1].get("r") or "") > 40, start[-1][1] if start else None)
    check("and says it's saved, with the spam tip", pg.is_visible("#nudgeDone") and "Saved!" in pg.inner_text("#comebackCard") and "spam" in pg.inner_text("#comebackCard") and not pg.is_visible("#nudgeEmail"), pg.inner_text("#comebackCard"))
    check("the device keeps the token and address (and that 3 emails were agreed to)", json.loads(pg.evaluate("localStorage.getItem('alefba-nudge')")) == {"token": "T" * 43, "email": "mum@example.com", "v": 2})
    pg.locator("#comebackCard").scroll_into_view_if_needed(); pg.screenshot(path="nudge/card_done.png")
    pg.wait_for_timeout(4500)
    check("counted for the stats", any(x[0] == "usage" and "nudge_on" in (x[1] or {}).get("e", []) for x in calls))
    pg.evaluate("closeLesson()"); finish_first(pg)
    mv = [x for x in calls if x[0] == "nudge"]
    check(f"the next lesson moves the emails, with the place as it is now ({mv[-1][1] if mv else None})", mv and mv[-1][1]["token"] == "T" * 43 and mv[-1][1].get("seq") == 3 and len(mv[-1][1].get("r") or "") > 40)
    check("not offered again", not pg.is_visible("#nudgeCard"))
    pg.evaluate("closeLesson(); showView('review')"); pg.wait_for_timeout(300)
    check("Settings shows it's on", pg.is_visible("#nudgeRow") and "mum@example.com" in pg.inner_text("#nudgeRow"))
    pg.locator("#nudgeRow").scroll_into_view_if_needed(); pg.screenshot(path="nudge/settings_on.png")
    pg.click("#nudgeStop"); pg.wait_for_timeout(300)
    check("Stop: tells the server and forgets it", any(x[0] == "nudge/stop" and x[1]["token"] == "T" * 43 for x in calls) and pg.evaluate("localStorage.getItem('alefba-nudge')") is None and "off" in pg.inner_text("#nudgeRow"))
    pg.click("#nudgeOn"); pg.wait_for_timeout(200)
    check("and it can be turned on again from Settings, which says how many emails can come", pg.is_visible("#nudgeSetCard") and "Up to 3 short emails" in pg.inner_text("#nudgeSetCard"))
    pg.locator("#nudgeSetCard").scroll_into_view_if_needed(); pg.screenshot(path="nudge/settings_form.png")
    check("no page errors", not errs, errs)
    c.close()
    # straight into the first lesson, without saying who's learning: it might be a child, so it asks for a grown-up's email
    c, pg, errs = page(b, {**st(), "profile": {"skipped": True, "goal": 2, "adult": False, "first": "new"}})
    finish_first(pg)
    check("not said who's learning: the come-back card comes first, not the question", pg.is_visible("#comebackCard") and not pg.is_visible("#whoCard"))
    open_email(pg); t = pg.inner_text("#comebackCard") if pg.is_visible("#nudgeCard") else ""
    check("its email box doesn't assume who it is (it might be a child): yours or a grown-up's, and the tick box says an adult is signing up", t and "Save your streak" in t and pg.get_attribute("#nudgeEmail", "placeholder") == "Email (yours or a grown-up's)" and "This is my email, and I'm an adult" in t, t)
    pg.evaluate("closeLesson()"); finish_first(pg)
    check("the next lesson asks who's learning", pg.is_visible("#whoCard") and not pg.is_visible("#comebackCard"))
    pg.click("#whoMe"); pg.wait_for_timeout(300)
    check("and answering doesn't offer the email a second time", not pg.is_visible("#nudgeCard") and "Got it" in pg.inner_text("#exBox"))
    check("no page errors", not errs, errs)
    c.close()
    # an adult, saying no thanks
    c, pg, errs = page(b, st(adult=True))
    finish_first(pg); open_email(pg)
    check("for an adult it says 'your email'", "Save your streak" in pg.inner_text("#comebackCard") and pg.get_attribute("#nudgeEmail", "placeholder") == "Your email" and "I'm an adult, and this is my email" in pg.inner_text("#comebackCard"))
    pg.locator("#comebackCard").scroll_into_view_if_needed(); pg.screenshot(path="nudge/card_adult.png")
    check("inside the card, it has no second No thanks: one soft Later", pg.locator("#nudgeNo").count() == 0 and pg.inner_text("#comebackNo") == "Later")
    pg.click("#comebackNo"); pg.wait_for_timeout(200)
    check("Later closes it all", not pg.is_visible("#nudgeCard") and not pg.is_visible("#comebackCard"))
    c.close()
    # a server that says no
    c, pg, errs = page(b, st(), start_status=429)
    finish_first(pg); open_email(pg); pg.fill("#nudgeEmail", "mum@example.com"); pg.check("#nudgeAgree"); pg.click("#nudgeGo"); pg.wait_for_timeout(400)
    check("a refusal is explained and nothing is kept", "try again tomorrow" in pg.inner_text("#nudgeCard") and pg.evaluate("localStorage.getItem('alefba-nudge')") is None and pg.is_visible("#nudgeEmail"))
    c.close()
    # coming from the email
    calls.clear()
    c, pg, errs = page(b, st({"a1-1": True}), url=URL + "?ref=email"); pg.wait_for_timeout(4500)
    check("a visit from the email is counted, and the address bar tidied", any(x[0] == "usage" and "from_email" in (x[1] or {}).get("e", []) for x in calls) and "ref=email" not in pg.url)
    check("no page errors", not errs, errs)
    c.close(); b.close()
print(f"{sum(res)}/{len(res)} passed")
