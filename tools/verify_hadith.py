"""Check every daily hadith (bundled in the app and published from the dashboard), and every hadith or dhikr text
edited or added under "overrides" (app 1.2), against الدرر السنية (dorar.net public API).

    python tools/verify_hadith.py   ->  hadith-checks.json  (keyed by the hadith text with its diacritics removed)

This copy runs on GitHub (.github/workflows/verify-hadith.yml) after every save from the dashboard, because dorar.net
cannot be called from the dashboard page itself. It checks only the hadiths added from the dashboard.

Same rule as marketing/farhoon-daily-videos/src/verify_hadith.py: "ok" only when a close match is in Bukhari or Muslim,
or graded صحيح/حسن by a named scholar with no weak grading among the close matches. Anything else needs a human look.
Already checked texts are skipped; pass --all to check them again.
"""
import json, re, html, difflib, urllib.parse, urllib.request, time, sys, pathlib, datetime

HERE = pathlib.Path(__file__).resolve().parents[1]
CONTENT = HERE
OUT = HERE / "hadith-checks.json"

norm = lambda t: re.sub("[إأآٱ]", "ا", re.sub(r"[ً-ْٰـ]", "", t)).replace("ى", "ي").replace("ة", "ه")
words = lambda t: re.sub(r"[^\w\s]", " ", norm(t)).split()
key = lambda t: " ".join(words(t))


def dorar(q):
    url = "https://dorar.net/dorar_api.json?skey=" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (hadith-check)"})
    raw = json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8"))["ahadith"]["result"]
    res = []
    for blk in re.split(r'<div class="hadith"', raw)[1:]:
        txt = html.unescape(re.sub(r"<[^>]+>", "", blk.split('<div class="hadith-info">')[0])).strip()
        txt = re.sub(r"^\s*\d+\s*-\s*", "", re.sub(r"^[^>]*>", "", txt))
        info = blk.split('<div class="hadith-info">')[1] if '<div class="hadith-info">' in blk else ""
        f = dict(re.findall(r'<span class="info-subtitle">\s*([^<:]+):?\s*</span>\s*(?:<span[^>]*>)?\s*([^<]*)', info))
        res.append(dict(text=txt, rawi=f.get("الراوي", "").strip(), scholar=f.get("المحدث", "").strip(), book=f.get("المصدر", "").strip(),
                        number=f.get("الصفحة أو الرقم", "").strip(), grade=f.get("خلاصة حكم المحدث", "").strip()))
    return res


def check(text):
    res = dorar(" ".join(words(text)[:9]))
    # A short search can miss the Bukhari or Muslim narration, so a longer one is tried too.
    if not any(re.search("صحيح البخاري|صحيح مسلم", r["book"]) for r in res) and len(words(text)) > 9:
        time.sleep(1.5)
        res += dorar(" ".join(words(text)[:16]))
    for r in res:
        r["similarity"] = round(difflib.SequenceMatcher(a=words(text), b=words(r["text"])).ratio(), 2)
    res.sort(key=lambda r: -r["similarity"])
    top = res[:3]
    close = [r for r in top if r["similarity"] >= 0.55]
    sahihayn = [r for r in close if re.search("صحيح البخاري|صحيح مسلم", r["book"])]
    graded = [r for r in close if re.search("صحيح|حسن", r["grade"]) and not re.search("ضعيف|لا يصح|منكر|موضوع", r["grade"])]
    weak = [r for r in close if re.search("ضعيف|لا يصح|منكر|موضوع|باطل", r["grade"])]
    status = "ok" if sahihayn or (graded and not weak) else "review"
    note = "في الصحيحين" if sahihayn else ("مصحَّح" if graded and not weak else ("اختلاف في الحكم" if weak else "لم يثبت تطابق"))
    best = (sahihayn or graded or top or [{}])[0]
    return {"status": status, "note": note, "similarity": best.get("similarity", 0), "book": best.get("book", ""), "number": best.get("number", ""),
            "scholar": best.get("scholar", ""), "grade": best.get("grade", ""), "dorarText": best.get("text", "")[:400],
            "url": "https://dorar.net/hadith/search?q=" + urllib.parse.quote(" ".join(words(text)[:9])),
            "checkedAt": datetime.date.today().isoformat()}


# Collections whose text is hadith or dhikr: from app 1.2 the dashboard can edit or add it («قادم في 1.2»).
HADITH_COLLECTIONS = ("hisn", "adhkar", "duas", "ruqyah", "nawawi", "qudsi")


def override_texts(data):
    out = []
    for c in HADITH_COLLECTIONS:
        o = (data.get("overrides") or {}).get(c) or {}
        out += [e.get("text") for e in (o.get("edit") or {}).values() if isinstance(e, dict) and isinstance(e.get("text"), str)]
        out += [a.get("text") for a in (o.get("add") or []) if isinstance(a, dict) and isinstance(a.get("text"), str)]
    return [t for t in out if t.strip()]


def main():
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    texts = []
    for f in ("draft.json", "content.json", "preview.json"):
        p = CONTENT / f
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            texts += [d.get("text", "") for d in data.get("daily", []) if d.get("text")]
            texts += override_texts(data)
    again = "--all" in sys.argv
    n = 0
    for t in dict.fromkeys(texts):
        k = key(t)
        if k in done and not again and done[k].get("status") != "error":
            continue
        try:
            done[k] = check(t)
        except Exception as e:  # network trouble: keep going, mark it so the next run retries
            done[k] = {"status": "error", "note": str(e)[:120], "checkedAt": datetime.date.today().isoformat()}
        n += 1
        print(n, done[k]["status"], done[k].get("note", ""), t[:40])
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        time.sleep(1.5)
    ok = sum(1 for v in done.values() if v["status"] == "ok")
    print(f"{OUT}: {len(done)} checked, {ok} ok, {len(done) - ok} need a look")


if __name__ == "__main__":
    main()
