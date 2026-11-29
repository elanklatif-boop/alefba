# The match card: every box lines up with the one beside it (they used to be different heights, so the columns drifted
# apart), matched pairs are marked (green, with a tick), and saying a word aloud when it's tapped can be switched off
# (it makes matching easier); the switch is remembered and works in the memory game too.
import json, sys
from playwright.sync_api import sync_playwright
OK = []
def check(n, ok, x=""): OK.append(bool(ok)); print("PASS" if ok else "FAIL", n, "" if ok else x)
ST = {"done": {}, "items": {}, "days": [], "talks": {}, "prefs": {"lang": "en", "fing": "auto"}, "log": {}, "speak": 1, "read": 1,
      "profile": {"name": "Sara", "goal": 2, "adult": True, "speakSelf": 1, "readSelf": 1, "reasons": []}}
MATCH = """(() => { const ws = ['آب','بابا','پا'].map(f => WORDS.find(W => W.fa === f)).filter(Boolean);
  const ex = { type: 'match', title: 'Match each word to its meaning', key: 'm', pairs: ws.map(W => ({ l: W.fa, sub: W.tr, r: W.m, pic: picOf(W), audio: wordAudio(W), key: 'word:' + W.tr })) };
  window.__said = 0; const o = speak; speak = function () { window.__said++; return o.apply(this, arguments); };
  startLesson({ id: 'x', title: 'x', practice: true }, [ex]); })()"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (1280, 390):
        c = b.new_context(viewport={"width": w, "height": 844}, color_scheme="dark")
        c.add_init_script("if (!sessionStorage.getItem('s')) { sessionStorage.setItem('s', 1); localStorage.setItem('alefba-v3', " + json.dumps(json.dumps(ST)) + ") }")
        pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto("http://127.0.0.1:8811/?nostats"); pg.wait_for_timeout(1100)
        pg.evaluate("document.querySelectorAll('.sheet-wrap').forEach(x => x.hidden = true)")
        pg.evaluate(MATCH); pg.wait_for_timeout(300)
        rows = pg.evaluate("[...document.querySelectorAll('#exBox .mitem')].map(b => { const r = b.getBoundingClientRect(); return [b.dataset.side, Math.round(r.top), Math.round(r.height)]; })")
        L = [r for r in rows if r[0] == "l"]; R = [r for r in rows if r[0] == "r"]
        check(f"{w}px: each Persian word lines up with the meaning beside it (same top, same height)", all(a[1] == b2[1] and a[2] == b2[2] for a, b2 in zip(L, R)), rows)
        pg.click("#exBox .mitem[data-side='l'][data-i='0']"); pg.wait_for_timeout(100)
        check(f"{w}px: tapping a Persian word says it (as before)", pg.evaluate("window.__said") == 1)
        pg.click("#exBox .mitem[data-side='r'][data-i='0']"); pg.wait_for_timeout(250)
        st = pg.evaluate("(() => { const m = document.querySelector('#exBox .mitem.matched'); const cs = getComputedStyle(m), a = getComputedStyle(m, '::after'); return { bd: cs.borderStyle, tick: a.content }; })()")
        check(f"{w}px: a matched pair is marked with a tick, not a dashed (empty-looking) box", st["bd"] == "solid" and "✓" in st["tick"], st)
        if w == 1280:
            pg.click("#tapSoundBtn"); pg.wait_for_timeout(100)
            check("the switch says words won't be said now", "aren't said" in pg.inner_text("#tapSoundBtn") and pg.get_attribute("#tapSoundBtn", "aria-pressed") == "false")
            pg.click("#exBox .mitem[data-side='l'][data-i='1']"); pg.wait_for_timeout(100)
            check("…and tapping a word no longer says it", pg.evaluate("window.__said") == 1, pg.evaluate("window.__said"))
            pg.reload(); pg.wait_for_timeout(1100); pg.evaluate("document.querySelectorAll('.sheet-wrap').forEach(x => x.hidden = true)")
            pg.evaluate("startLesson({ id: 'g', title: 'g', practice: true }, [{ type: 'memory', words: picWords(WORDS).slice(0, 3) }])"); pg.wait_for_timeout(300)
            pg.evaluate("window.__said = 0; const o = speak; speak = function () { window.__said++; return o.apply(this, arguments); }; 0")
            check("it's remembered, and the memory game has the same switch", "aren't said" in pg.inner_text("#tapSoundBtn"))
            n = pg.evaluate("document.querySelectorAll('.mem-card').length")
            for i in range(n):
                if pg.evaluate(f"!!document.querySelector('#mem-{i} .mem-fa')"): pg.click(f"#mem-{i}"); break
            pg.wait_for_timeout(150)
            check("…where a word card turned over isn't said either", pg.evaluate("window.__said") == 0, pg.evaluate("window.__said"))
            pg.click("#tapSoundBtn"); pg.wait_for_timeout(100)
            check("switched back on", "are said" in pg.inner_text("#tapSoundBtn") and pg.evaluate("tapSoundOn()"))
        check(f"{w}px: no page errors", not errs, errs); c.close()
    b.close()
print(f"{sum(OK)}/{len(OK)}"); sys.exit(0 if all(OK) else 1)
