#!/usr/bin/env python3
"""Ingest Duke's Duolingo lesson log into Patois's language courses.

Duke logs every exercise it solves (prompt, answer, choices) in duke/scripts/lessons*.jsonl.
This dedupes them and appends them as units (ids `duke1`, `duke2`, ...) to the matching
content/courses/<language>.json, creating the course and its Languages catalog entry when Patois
has none. Held-off Tatoeba packs are replaced by the Duke units alone (Duolingo's sentences are
checked; the Tatoeba ones were not). Rerunnable: old duke units are dropped first. Then deploy.

  python3 scripts/duke-packs.py
"""
import glob, gzip, json, os, random

DUKE = os.path.join(os.path.dirname(__file__), "../../duke/scripts")
COURSES = os.path.join(os.path.dirname(__file__), "../content/courses")
CATALOG = os.path.join(os.path.dirname(__file__), "../content/catalog.json")
PER_LESSON, PER_UNIT = 10, 10
CAP = 3000  # ponytail: newest 3000 per language adds 30 units and ~1MB; raise if the skill tree copes
NAMES = {"es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese", "ja": "Japanese",
         "zh": "Chinese", "ko": "Korean", "ru": "Russian", "ar": "Arabic", "hi": "Hindi", "nl": "Dutch",
         "sv": "Swedish", "tr": "Turkish", "el": "Greek", "pl": "Polish", "cy": "Welsh", "ga": "Irish",
         "hu": "Hungarian", "da": "Danish", "id": "Indonesian", "vi": "Vietnamese", "uk": "Ukrainian",
         "ro": "Romanian", "cs": "Czech", "he": "Hebrew", "yi": "Yiddish", "sw": "Swahili", "hw": "Hawaiian",
         "la": "Latin", "eo": "Esperanto", "zu": "Zulu", "gd": "Scottish Gaelic", "fi": "Finnish",
         "tl": "Tagalog", "ht": "Haitian Creole", "gn": "Guarani", "nv": "Navajo", "tlh": "Klingon"}


def rows():
    files = sorted(glob.glob(f"{DUKE}/lessons*.jsonl*"), key=os.path.getmtime)  # oldest first, newest wins
    for f in files:
        with (gzip.open(f, "rt") if f.endswith(".gz") else open(f)) as fh:
            for line in fh:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue  # a half-written last line while the runner appends


def exercise(r, answers):
    """One Duke row to one Patois exercise, or None when there is nothing to grade."""
    prompt, ans = (r.get("prompt") or "").strip(), (r.get("answer") or "").strip()
    choices = [c for c in (r.get("choices") or []) if isinstance(c, str) and c.strip()]
    pairs = r.get("pairs") or []
    if r.get("type") == "match" and len(pairs) >= 2:
        return {"type": "match", "question": "Tap the matching pairs", "answer": "matched", "pairs": [list(p) for p in pairs[:5]]}
    if not prompt or not ans:
        return None
    if r.get("via") == "index" and ans in choices:
        wrong = list(dict.fromkeys(c for c in choices if c != ans))  # Duolingo repeats choices sometimes
        if not wrong:
            return None
        opts = [ans] + random.sample(wrong, min(3, len(wrong)))
        random.shuffle(opts)  # the app renders choices in file order
        return {"type": "cloze" if "___" in prompt else "translation", "question": prompt, "answer": ans, "choices": opts}
    words = ans.split()
    if r.get("via", "").startswith("tokens") or (choices and len(words) > 2):
        # Word bank: the answer's own tokens plus up to 4 decoys, graded on the joined words.
        used = {w.lower().strip(".,!?") for w in words}
        decoys = [c for c in choices if c.lower() not in used][:4]
        bank = words + decoys
        random.shuffle(bank)
        return {"type": "sentence", "question": prompt, "answer": " ".join(words), "words": bank}
    # Typed answers carry no choices: borrow three other answers from the same language.
    others = [a for a in random.sample(answers, min(12, len(answers))) if a != ans][:3]
    if len(others) < 3:
        return None
    opts = [ans] + others
    random.shuffle(opts)
    return {"type": "translation", "question": prompt, "answer": ans, "choices": opts}


def build():
    random.seed(7)  # stable output, so a rebuild only changes what is new
    by_lang = {}
    for r in rows():
        c = r.get("course")
        if c not in NAMES:
            continue
        key = (r.get("prompt"), r.get("answer"), json.dumps(r.get("pairs")))
        by_lang.setdefault(c, {})[key] = r  # dict keeps first-seen order; re-seen rows keep their slot
    with open(CATALOG) as fh:
        cat = json.load(fh)
    cat["categories"].pop("duke", None)
    listed = cat["categories"]["languages"]["subjects"]
    by_name = {x["name"]: x for x in listed}
    total = 0
    for c, seen in sorted(by_lang.items()):
        recent = list(seen.values())[-CAP:][::-1]  # newest first
        answers = [r["answer"] for r in recent if r.get("answer") and r.get("via", "").startswith("type")]
        exs = [e for e in (exercise(r, answers) for r in recent) if e]
        if not exs:
            continue
        name = NAMES[c]
        sid = by_name[name]["id"] if name in by_name else name.lower().replace(" ", "_")
        path = f"{COURSES}/{sid}.json"
        pack = json.load(open(path)) if os.path.exists(path) else {}
        if name not in by_name:
            pack["units"] = []  # new course, or a held-off Tatoeba pack: Duke's checked sentences only
        units = [u for u in pack.get("units", []) if not u["id"].startswith("duke")]
        for i, e in enumerate(exs):
            e["id"] = f"{sid}_duke_{i}"
        lessons = [exs[i:i + PER_LESSON] for i in range(0, len(exs), PER_LESSON)]
        for u in range((len(lessons) + PER_UNIT - 1) // PER_UNIT):
            units.append({"id": f"duke{u + 1}", "title": f"Practice {u + 1}",
                          "lessons": [{"id": f"duke{u + 1}l{j + 1}", "title": f"Lesson {u * PER_UNIT + j + 1}", "exercises": ex}
                                      for j, ex in enumerate(lessons[u * PER_UNIT:(u + 1) * PER_UNIT])]})
        pack.update({"id": sid, "name": name, "category": "languages", "units": units})
        pack.setdefault("icon", "fa-solid fa-language")
        pack.setdefault("level", "Beginner to Intermediate")
        pack.setdefault("lang", c)
        pack["version"] = pack.get("version", 0) + 1
        with open(path, "w") as fh:
            json.dump(pack, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        if name not in by_name:
            by_name[name] = {"id": sid, "name": name, "icon": pack["icon"], "level": pack["level"],
                             "packPath": f"/content/courses/{sid}.json", "lang": pack["lang"]}
            listed.append(by_name[name])
        total += len(exs)
    with open(CATALOG, "w") as fh:
        json.dump(cat, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return total


def selfcheck():
    t = exercise({"type": "translate", "via": "tokens", "prompt": "Cha tèid mi.", "answer": "I will not go.", "choices": ["i", "will", "not", "go", "train"]}, [])
    assert t["type"] == "sentence" and t["answer"] == "I will not go." and set(t["answer"].split()) <= set(t["words"]) and "train" in t["words"]
    g = exercise({"type": "gapFill", "via": "index", "prompt": "Dreasa ___.", "answer": "gheal", "choices": ["gheal", "geal"]}, [])
    assert g["type"] == "cloze" and g["answer"] in g["choices"]
    m = exercise({"type": "match", "pairs": [["a", "b"], ["c", "d"]]}, [])
    assert m["type"] == "match" and len(m["pairs"]) == 2
    assert exercise({"type": "completeReverseTranslation", "via": "type", "prompt": "x", "answer": ""}, []) is None
    y = exercise({"type": "translate", "via": "type", "prompt": "Goodbye", "answer": "Slán"}, ["Dia duit", "Go raibh maith agat", "Slán", "Oíche mhaith", "Maidin mhaith"])
    assert y["type"] == "translation" and y["answer"] in y["choices"] and len(set(y["choices"])) == 4


if __name__ == "__main__":
    selfcheck()
    print(f"{build()} Duke exercises merged into content/courses/")
