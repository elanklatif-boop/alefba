# What brings people back, on the finish screen of the first lessons: after the first lesson everyone gets the "Save
# your streak" card (tomorrow's lesson by email, the box right there; or a calendar reminder instead); then "who's learning?"
# (twice, for someone who passes over it), then the home-screen icon; and the offers are counted.
import json, sys
from playwright.sync_api import sync_playwright
FREE = {"talks": True, "plans": True, "signedIn": False, "canTalk": True, "kind": None, "plan": None, "left": 3, "free": 3, "prices": {"basic": "$5", "unlimited": "$6.49", "yearly": "$39"}}
res = []
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
CARDS = "['comebackCard','whoCard','nudgeCard','installBanner','remindCard'].filter(i => { const e = document.querySelector('#exBox #' + i); return e && e.offsetParent !== null; })"
def fresh(b):
    c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
    sent = []; c.route("**/api/usage*", lambda r: (sent.append(r.request.post_data or ""), r.fulfill(status=204, body=""))[1])
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    pg.goto("http://127.0.0.1:8811/"); pg.wait_for_timeout(1300)
    pg.click("#obHeard"); pg.wait_for_timeout(600)   # Already speak some Persian? (the free first lesson that starts with words they know)
    return c, pg, errs, sent
def finish(pg, first=False):
    if not first: pg.evaluate("openLesson(nextLesson())"); pg.wait_for_timeout(300)
    pg.evaluate("finishLesson()"); pg.wait_for_timeout(500); return pg.evaluate(CARDS)
with sync_playwright() as p:
    b = p.chromium.launch()
    # 1. passes over everything
    c, pg, errs, sent = fresh(b)
    seen = [finish(pg, True)]
    for _ in range(5): pg.evaluate("closeLesson()"); pg.wait_for_timeout(200); seen.append(finish(pg))
    check("lesson 1: save your streak (with its email box inside)", seen[0] == ["comebackCard", "nudgeCard"], seen)
    check("lessons 2 and 3: who's learning", seen[1] == ["whoCard"] and seen[2] == ["whoCard"], seen)
    check("lesson 4: the home-screen icon", seen[3] == ["installBanner"], seen)
    check("lessons 5 and 6: nothing more to ask", seen[4] == [] and seen[5] == [], seen)
    pg.wait_for_timeout(4500)
    check("the card is counted once (comeback_show), and no email offer was opened", sum(s.count("comeback_show") for s in sent) == 1 and not any("nudge_show" in s for s in sent), sent)
    check("no page errors (passes over)", not errs, errs); c.close()
    # 2. one tap on the calendar
    c, pg, errs, sent = fresh(b)
    finish(pg, True)
    check("the calendar is the small option: hidden until asked for", not pg.is_visible("#comebackCal") and pg.is_visible("#comebackUseCal"))
    t0 = pg.inner_text("#comebackCard")
    check("the card carries the 3-day challenge too: day 1 of 3, and what day 3 unlocks", "Day 1 of 3" in t0 and "certificate" in t0 and "bonus conversation" in t0 and pg.locator("#comebackCard .ch3-flames i.on").count() == 1 and not pg.locator("#ch3Card").count(), t0)
    pg.click("#comebackUseCal"); pg.wait_for_timeout(200)
    t = pg.inner_text("#comebackCard"); want = pg.evaluate("(() => { const d = new Date(), q = Math.round((d.getHours() * 60 + d.getMinutes()) / 15) * 15 % 1440; return hm12(String(Math.floor(q / 60)).padStart(2, '0') + ':' + String(q % 60).padStart(2, '0')); })()")
    check(f"the card: save your streak, and (once asked for) a reminder tomorrow at about this time ({want})", "Save your streak" in t and f"Remind me tomorrow at {want}" in t and "daily" not in t, t)
    href = pg.get_attribute("#comebackCal", "href")
    check("on this (non-Apple) browser the button is Google Calendar, just tomorrow (no repeat)", href.startswith("https://calendar.google.com/") and "FREQ" not in href and "recur" not in href and pg.get_attribute("#comebackCal", "target") == "_blank", href)
    import urllib.parse
    det = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)["details"][0]
    check("the reminder's link carries the learner's place, so it opens their lessons in any browser", "https://learnalefba.com/?ref=reminder&r=" in det and len(det.split("&r=")[1]) > 40 and "&r=" in pg.get_attribute("#comebackCalOther", "href"), det)
    check("and the phone's other calendar (.ics, once) is a small link", "/api/reminder.ics" in pg.get_attribute("#comebackCalOther", "href") and "once=1" in pg.get_attribute("#comebackCalOther", "href"))
    pg.click("#comebackChange"); pg.fill("#comebackTime", "19:30"); pg.wait_for_timeout(100)
    check("Change the time: the button and both links follow", "7:30 pm" in pg.inner_text("#comebackCal") and "T193000" in pg.get_attribute("#comebackCal", "href") and "t=1930" in pg.get_attribute("#comebackCalOther", "href"))
    pg.locator("#comebackCard").scroll_into_view_if_needed(); pg.screenshot(path=(sys.argv[1] if len(sys.argv) > 1 else "/tmp/") + "returns_comeback.png")
    pg.evaluate("document.getElementById('comebackCal').addEventListener('click', e => e.preventDefault())"); pg.click("#comebackCal"); pg.wait_for_timeout(600)
    t2 = pg.inner_text("#comebackCard")
    check("one tap: for tomorrow (not a daily one in Settings), and it doesn't claim it's saved: it says to tap Add in the calendar", "Reminder added" not in t2 and "tap Add" in t2 and "7:30 pm" in t2 and pg.evaluate("S.prefs.remindOnce") == "19:30" and not pg.evaluate("S.prefs.remind"), t2)
    check("with a way to open the calendar again (the same link)", pg.get_attribute("#comebackCalAgain", "href").startswith("https://calendar.google.com/") and "T193000" in pg.get_attribute("#comebackCalAgain", "href"), t2)
    pg.wait_for_timeout(4500)
    check("and it's counted (cal_on, and cb_cal for the first-lesson table)", any("cal_on" in s for s in sent) and any("cb_cal" in s for s in sent), sent)
    pg.evaluate("closeLesson()"); pg.wait_for_timeout(200)
    seen = [finish(pg), None]; pg.evaluate("closeLesson()"); pg.wait_for_timeout(200); seen[1] = finish(pg)
    check("later lessons don't ask about the email or the calendar again", not any(x in seen[0] + seen[1] for x in ("comebackCard", "nudgeCard", "remindCard")), seen)
    check("no page errors (calendar)", not errs, errs); c.close()
    # 3. on an iPhone the big button is the phone's own calendar
    c = b.new_context(**p.devices["iPhone 13"])
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
    c.route("**/api/usage*", lambda r: r.fulfill(status=204, body=""))
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    pg.goto("http://127.0.0.1:8811/"); pg.wait_for_timeout(1300); pg.click("#obHeard"); pg.wait_for_timeout(600)
    finish(pg, True); pg.click("#comebackUseCal"); pg.wait_for_timeout(200)
    check("iPhone: the button adds it to the iPhone's calendar, Google is the small link", "/api/reminder.ics" in pg.get_attribute("#comebackCal", "href") and "Google Calendar" in pg.inner_text("#comebackCalOther"))
    check("no page errors (iPhone)", not errs, errs); c.close()
    # 4. the email: its box is on the card from the start
    c, pg, errs, sent = fresh(b)
    finish(pg, True)
    t = pg.inner_text("#comebackCard")
    check("the email box and Save my streak are on the card straight away", pg.is_visible("#nudgeEmail") and pg.inner_text("#nudgeGo") == "Save my streak" and "Get tomorrow's lesson by email" in t and "lessons and streak" in t, t)
    check("and it says plainly how many emails can come, and that they stop", "At most 3 short emails" in t and "One tap stops them" in t, t)
    pg.wait_for_timeout(4500)
    check("showing it is counted once, as the card (not as a second offer)", sum(s.count("comeback_show") for s in sent) == 1 and not any("nudge_show" in s for s in sent), sent)
    check("no page errors (email)", not errs, errs); c.close()
    # 5. the big button after the first lesson goes straight on into the next lesson, and that's counted
    c, pg, errs, sent = fresh(b)
    finish(pg, True)
    mb = pg.inner_text("#mainBtn"); nx = pg.evaluate("lessonName(nextLesson())")
    check(f"the main button says Keep going, with the next lesson and its minutes ({mb})", mb.startswith(f"Keep going: {nx}, about ") and mb.endswith(" minutes"), mb)
    check("lesson 2 is short: just the letters the first lesson left out (about 2 minutes)", mb.endswith("about 2 minutes") and nx.startswith("Meet "), mb)
    pg.click("#mainBtn"); pg.wait_for_timeout(300)
    check("a tap straight after the finish (a double tap) doesn't skip the finish screen", pg.evaluate("!!(R && R.finish)"))
    pg.wait_for_timeout(700); pg.click("#mainBtn"); pg.wait_for_timeout(500)
    check("a tap on it starts that lesson: the left-out letters, 9 cards", pg.evaluate("!!(R && !R.finish && R.laterOnly)") and pg.evaluate("R.queue.length") <= 10, pg.evaluate("R && R.queue.length"))
    pg.evaluate("closeLesson()"); pg.wait_for_timeout(4500)
    check("counted as cb_keep", any("cb_keep" in s for s in sent), sent)
    finish(pg)
    mb2 = pg.inner_text("#mainBtn")
    check(f"after lesson 2 it says Keep going again, into the lesson it came out of, without minutes when it's longer ({mb2})", mb2.startswith("Keep going: ") and "Shapes in words" in mb2, mb2)
    check("…and lesson 2 didn't tick that lesson off: it's still next", pg.evaluate("!S.done['a1-2'] && nextLesson().id === 'a1-2' && !S.later"))
    check("no page errors (keep going)", not errs, errs); c.close()
    # 6. Later is counted
    c, pg, errs, sent = fresh(b)
    finish(pg, True)
    check("the way out is a soft Later, not No thanks", pg.inner_text("#comebackNo") == "Later")
    pg.click("#comebackNo"); pg.wait_for_timeout(4500)
    check("Later closes the card and is counted (cb_no)", not pg.is_visible("#comebackCard") and any("cb_no" in s for s in sent), sent)
    c.close()
    # 7. nobody has said who's learning: the email form asks for a grown-up's email, never a child's own
    c, pg, errs, sent = fresh(b)
    finish(pg, True)
    check("not said who's learning: the box takes their own email or a grown-up's, and the tick box says an adult is signing up", pg.get_attribute("#nudgeEmail", "placeholder") == "Email (yours or a grown-up's)" and "I'm an adult (or the parent or guardian" in pg.inner_text("#comebackCard"), pg.inner_text("#comebackCard"))
    c.close()
    # 8. inside Instagram's browser: email first; on an iPhone no calendar (it can't open there); on Android it opens in Chrome
    IG_IOS = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 357.0.0.25.101 (iPhone15,2; iOS 18_1; en_US; en; scale=3.00; 1179x2556; 659315223)"
    IG_AND = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Build/AP2A.240905.003; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/129.0.6668.100 Mobile Safari/537.36 Instagram 357.0.0.25.101 Android (34/14; 420dpi; 1080x2205; Google/google; Pixel 8; shiba; shiba; en_US; 659315229)"
    for name, ua in (("iPhone", IG_IOS), ("Android", IG_AND)):
        c = b.new_context(viewport={"width": 390, "height": 844}, user_agent=ua, has_touch=True, is_mobile=True)
        c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
        sent2 = []; c.route("**/api/usage*", lambda r: (sent2.append(r.request.post_data or ""), r.fulfill(status=204, body=""))[1])
        pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
        pg.goto("http://127.0.0.1:8811/"); pg.wait_for_timeout(1300); pg.click("#obHeard"); pg.wait_for_timeout(600)
        finish(pg, True)
        check(f"Instagram on {name}: the email box is the main thing on the card", pg.is_visible("#nudgeEmail") and "btn primary" in pg.get_attribute("#nudgeGo", "class"))
        if name == "iPhone":
            check("…and no calendar is offered at all (it can't open from inside Instagram)", not pg.locator("#comebackCal").count() and not pg.locator("#comebackUseCal").count(), pg.inner_text("#comebackCard"))
        else:
            pg.click("#comebackUseCal"); pg.wait_for_timeout(200)
            h = pg.get_attribute("#comebackCal", "href") or ""
            check("…the calendar opens Google Calendar in Chrome, with the plain page as the fallback", h.startswith("intent://calendar.google.com/calendar/render?") and "package=com.android.chrome" in h and "S.browser_fallback_url=https%3A%2F%2Fcalendar.google.com" in h and "opens Chrome" in pg.inner_text("#comebackCal"), h)
        pg.wait_for_timeout(4500)
        check(f"…and opening inside Instagram is counted (open_inapp, {name})", any("open_inapp" in s for s in sent2), sent2)
        pg.screenshot(path=(sys.argv[1] if len(sys.argv) > 1 else "/tmp/") + f"returns_instagram_{name}.png")
        check(f"no page errors (Instagram {name})", not errs, errs); c.close()
    b.close()
print(f"{sum(res)} of {len(res)} passed")
