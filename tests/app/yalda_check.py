# learnalefba.com/yalda: tap to begin (a sparkle, then Grandma's line), tap the book (music builds 2.5 s)  for a Hafez fâl (20, none repeated until all are seen), take another, show it big
# for a class, the picture to send, the five Yalda words, and the links into Yalda bingo, balloons and the story.
import json
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:8811/"
res = []
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []; sent = []
    c = b.new_context(viewport={"width": 390, "height": 844})
    def got(r):
        try: sent.extend(json.loads(r.request.post_data or "{}").get("e", []))
        except Exception: pass
        r.fulfill(status=200, body="{}")
    c.route("**/api/usage", got)
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body='{"talks":true,"plans":true,"signedIn":false}'))
    c.add_init_script("window.__played = []; const _p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { window.__played.push((this.src || '').split('/').pop()); return _p.call(this); };")
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "yalda.html"); pg.wait_for_timeout(800)
    check("the page opens on Tap to begin, asking for a wish and sound on", pg.is_visible("#begin") and "make a wish" in pg.inner_text("#begin").lower() and "Sound on" in pg.inner_text("#begin"))
    check("nothing plays before the tap", pg.evaluate("window.__played.length") == 0)
    pg.click("#begin"); pg.wait_for_timeout(1200)
    check("one tap: the begin screen goes, the sparkle plays, then Grandma's line (lit up while she says it)", not pg.locator("#begin").count() and pg.evaluate("window.__played") == ["yalda_sparkle.mp3", "yalda_hafez.mp3"] and pg.evaluate("document.getElementById('say').classList.contains('speaking')"), pg.evaluate("window.__played"))
    check("the five words wait until the first fâl", not pg.is_visible("#wordsSec"))
    check("the page opens on the book, with the wish and what families say", pg.is_visible("#book") and "ای حافظ" in pg.inner_text("#say") and not pg.is_visible("#fal"))
    check("20 couplets are in the page", pg.evaluate("JSON.parse(document.getElementById('falData').textContent.replace('/*FAL_DATA*/','')).length") == 20)
    seen = []
    for i in range(20):
        pg.click("#book")
        if i == 0:
            pg.wait_for_timeout(1200)
            check("tapping the book: the music starts, Grandma stops, the book glows, and no fâl yet", pg.evaluate("window.__played").count("yalda_open.mp3") == 1 and not pg.evaluate("document.getElementById('say').classList.contains('speaking')") and pg.evaluate("document.getElementById('book').classList.contains('building')") and not pg.is_visible("#fal"))
            pg.click("#book", force=True); pg.wait_for_timeout(1500)
            check("a second tap while it builds doesn't start it again", pg.evaluate("window.__played").count("yalda_open.mp3") == 1)
        else: pg.wait_for_timeout(2650)
        seen.append(pg.inner_text("#verse"))
        if i == 0:
            check("a fâl: two lines of Persian, how to say them, the meaning and a line for the wish", pg.is_visible("#fal") and pg.locator("#verse span").count() == 2 and pg.locator("#finglish span").count() == 2 and "What it says" in pg.inner_text("#meaning") and "For your wish" in pg.inner_text("#forwish"))
            check("the book is hidden while the fâl shows", not pg.is_visible("#book"))
            check("the five words show right under the fâl", pg.is_visible("#wordsSec") and pg.evaluate("document.getElementById('fal').compareDocumentPosition(document.getElementById('wordsSec')) & 4") > 0 and pg.evaluate("document.getElementById('wordsSec').getBoundingClientRect().top > document.getElementById('fal').getBoundingClientRect().bottom"))
        pg.click("#againBtn"); pg.wait_for_timeout(100)
    check("Take another goes back to the book, for the next wish", pg.is_visible("#book") and not pg.is_visible("#fal"))
    check("all 20 come up once before any repeats", len(set(seen)) == 20, len(set(seen)))
    check("no Hear it for the fâl until its recording exists", (pg.click("#book"), pg.wait_for_timeout(2650), not pg.is_visible("#hearFal"))[2])
    with pg.expect_download() as dl: pg.click("#saveBtn")
    check("Save the picture gives a picture", dl.value.suggested_filename == "my-yalda-fal.png")
    words = pg.evaluate("[...document.querySelectorAll('#words .word')].map(w => w.innerText.replace(/\\s+/g,' '))")
    check("five Yalda words, watermelon with books vs everyday", len(words) == 5 and "hendevâne" in words[0] and "hendune" in words[0] and "people say" in words[0].lower())
    check("the family's recordings are marked real voice", pg.locator("#words .rv").count() == 6)
    pg.click("#bigBtn"); pg.wait_for_timeout(300)
    check("show it big: only the fâl, and a way out", pg.evaluate("document.body.classList.contains('big')") and not pg.is_visible("main") and not pg.is_visible("#wordsSec") and pg.is_visible("#exitBig") and pg.is_visible("#fal"))
    pg.click("#exitBig"); pg.wait_for_timeout(200)
    check("exit big screen", not pg.evaluate("document.body.classList.contains('big')") and pg.is_visible("main"))
    check("links into the app for bingo, balloons and the story", [pg.get_attribute(i, "href") for i in ("#linkBingo", "#linkBalloons", "#linkStory")] == ["./#yalda-bingo", "./#yalda-balloons", "./#yalda-story"])
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(300)
    check("counted: opened, fâls taken, picture saved, shown big", all(e in sent for e in ("yalda_open", "yalda_begin", "yalda_fal", "yalda_share", "yalda_big")), set(sent))
    pg.click("#linkBingo"); pg.wait_for_timeout(1800)
    check("Yalda bingo opens in the app, set for a classroom screen", pg.is_visible("#bingo") and "Shab-e Yalda" in pg.inner_text("#bingoTitle") and pg.evaluate("document.body.classList.contains('class-play')"))
    pg.goto(BASE + "yalda.html"); pg.wait_for_timeout(500)
    check("Tap to begin shows once per visit (not again on reload)", not pg.locator("#begin").count())
    check("no page errors", not errs, errs)
    b.close()
print(f"yalda_check: {sum(res)} of {len(res)} passed")
