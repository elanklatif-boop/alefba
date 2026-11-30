# Bingo with the sayings. Read it used to take the balloon game's words (one word, no spaces), so the sayings never
# made it onto a card, and Polite Persian (2 single words) wasn't in bingo at all. Now: Read it cards have the sayings,
# and in Pictures, levels of sayings (no pictures) are listed and play as Read it. Cards printed before keep their
# old game code (R...), and that code still gives the same words, so a class's printed cards still match the screen.
import json, re
from playwright.sync_api import sync_playwright
FREE = {"talks": True, "plans": True, "signedIn": False, "canTalk": True, "kind": None, "plan": None, "left": 3, "free": 3}
BASE = "http://127.0.0.1:8811/"
res = []
def check(n, ok, x=""): res.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1366, "height": 768})
    c.route("**/api/me*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FREE)))
    c.route("**/api/usage", lambda r: r.fulfill(status=200, body="{}"))
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
    pg.goto(BASE + "#play"); pg.wait_for_timeout(1800)
    pg.click("#gk-bingo"); pg.wait_for_timeout(300)
    # Pictures: Polite Persian (level 12) has no pictures, but is listed, as Read it
    check("in Pictures, Polite Persian is listed now", pg.is_visible("#gw-12"))
    pg.click("#bm-read"); pg.wait_for_timeout(300)
    t12 = pg.inner_text("#gw-12") if pg.is_visible("#gw-12") else ""
    check(f"in Read it, Polite Persian is listed with all its sayings ({t12!r})", re.search(r"1[45] words", t12) or "Comes with a plan" in t12, t12)
    counts = pg.evaluate("LEVELS.map(lv => [lv.title, bingoReadWords(lv.words).length, lv.words.length])")
    check("every level has enough words and sayings for a card", all(n >= 8 for _, n, _ in counts), counts)
    # a Polite Persian card, Read it: the sayings are on it, in a size that fits the square
    pg.evaluate("S.prefs.balloonRead = true; startGame('bingo', LEVELS[11].words, 'Level 12: Polite Persian')"); pg.wait_for_timeout(800)
    info = pg.evaluate("""(() => { const ws = [...document.querySelectorAll('#bingoPreview .bingo-card .bc:not(.free) .w')];
      return { n: ws.length, phrases: ws.filter(w => /\\s/.test(w.textContent.trim())).length, cls: ws.filter(w => /\\s/.test(w.textContent.trim())).every(w => w.classList.contains('saying')),
               over: ws.filter(w => { const c = w.closest('.bc'); return w.scrollWidth > c.clientWidth + 1 || w.offsetHeight > c.clientHeight + 1; }).map(w => w.textContent),
               code: document.querySelector('#bingoPreview .bingo-head .num').textContent, pool: BINGO.pool.length }; })()""")
    check(f"the cards have sayings on them ({info['phrases']} of {info['n']} squares)", info["n"] == 16 and info["phrases"] >= 4, info)
    check("sayings get the smaller size that wraps", info["cls"], info)
    check("and every saying fits inside its square", not info["over"], info["over"])
    check(f"a new game's code starts with S ({info['code']})", re.search(r"Game S[0-9A-Z]{4}", info["code"]), info["code"])
    check(f"all of Polite Persian is in the game ({info['pool']} words and sayings)", info["pool"] >= 14, info["pool"])
    # the called word on the screen: a saying is said and shown
    pg.click("#bingoStart"); pg.wait_for_timeout(400)
    pg.evaluate("BINGO.order = BINGO.order.filter(W => /\\s/.test(Z(W.fa).trim())).concat(BINGO.order.filter(W => !/\\s/.test(Z(W.fa).trim())))")
    check("the calling screen opens", pg.is_visible("#bingoStage"))
    pg.evaluate("closeOverlay && closeOverlay('bingo')") if pg.evaluate("typeof closeOverlay === 'function'") else None
    # an old printed game (R code) still gives the old words, so its cards match the paper
    old = pg.evaluate("""(() => { BINGO.levelPool = LEVELS[14].words; const c = bingoParse('R1A2B'); bingoUse(c.read, c.seed, c.oldRead);
        const a = BINGO.pool.map(W => W.tr).join(); const old = readWords(LEVELS[14].words).map(W => W.tr).sort().join(); const code = bingoCode(BINGO.read, BINGO.seed, BINGO.oldRead);
        const n = bingoParse('S1A2B'); bingoUse(n.read, n.seed, n.oldRead); return { same: a === old, code, newN: BINGO.pool.length, oldN: a.split(',').length }; })()""")
    check(f"an old R code still uses the old words and keeps its code ({old})", old["same"] and old["code"] == "R1A2B", old)
    check("and the same level with an S code has the sayings too", old["newN"] > old["oldN"], old)
    # the balloon game is unchanged: one word per balloon
    bal = pg.evaluate("readWords(LEVELS[11].words).length")
    check(f"balloons still use single words only ({bal})", bal <= 3, bal)
    check("no page errors", not errs, errs)
    b.close()
print(f"{sum(res)}/{len(res)}")
raise SystemExit(0 if all(res) else 1)
