"""Build or update Alex's Obsidian course notes from the syllabus, without touching anything Alex has written.

    python3 engine/build_obsidian.py --vault "<path to the vault folder>"   [--dry-run]

Writes, inside the vault:
  DNA computing course/Course map.md                         the phases, with links
  DNA computing course/Phase N - <title>.md                   one per phase: goal and items in listening order
  DNA computing course/Phase N - <title>/<id> <title>.md      one per lesson, review, lab, podcast, video, audiobook, article
  Papers/<Author> <year> - <title>.md                         one per paper, linked to the lessons it goes with
  Start here.md, Ideas/                                       created once, never changed afterwards

Each generated note has a course block between two Obsidian comments (%% course:start ... %% and %% course:end %%) and a
"My notes" section below it. A rerun rewrites only the course block and the generator's own frontmatter keys (OWNED_KEYS);
everything else in the note, its file name and its folder are left alone. Notes are matched to syllabus items by their
`course-id` property, not by file name, so Alex can rename or move them. Nothing is ever deleted: an item that leaves the
syllabus keeps its note, and the run lists it. A note whose markers were removed is skipped and listed.

Alex's notes live only in the vault, never in this repository (it is public). Standard library only, so it runs anywhere."""
import argparse, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from listening import listening_order  # noqa: E402

COURSE = "DNA computing course"
PAPERS = "Papers"
BASE = "https://alcjudge81.github.io/dna-ai-audio"
REPO = "https://github.com/alcjudge81/dna-ai-audio"
START = "%% course:start. This block is rewritten when the course is updated. Write anywhere outside it. %%"
END = "%% course:end %%"
OWNED_KEYS = ["course-id", "kind", "track", "phase", "podcast", "minutes", "source", "doi"]
KIND_NAME = {"lesson": "lesson", "review": "phase review", "lab": "desk lab", "paper": "paper", "podcast": "podcast",
             "video": "video", "audiobook": "audiobook", "article": "article"}


# ---------- names ----------

def clean(s, n=80):
    s = re.sub(r'[<>:"/\\|?*#^\[\]]', "", s).replace("\u2019", "'")
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > n: s = s[:n].rsplit(" ", 1)[0]
    return s.rstrip(" .,;")


def paper_name(it):
    src = it.get("source", "")
    year = (re.findall(r"\((?:[A-Z][a-z]+ )?((?:19|20)\d\d)\)", src) or [""])[0]
    seg = src.split(",")[0].strip()
    first = re.split(r" and | \(", seg)[0].strip()
    if src.startswith("arXiv"): who = ""
    elif " and " in seg and "et al" not in seg: who = seg                     # two authors: "Zhang and Seelig"
    elif "et al" in first or " and " in src: who = first.replace(" et al.", "") + " et al."
    else: who = first
    head = " ".join(x for x in [who, year] if x)
    return clean(f"{head} - {it['title']}" if head else it["title"], 120)


def phase_name(ph):
    return clean(f"Phase {ph['n']} - {ph['title']}")


# ---------- reading the course ----------

def script_parts(item_id):
    """Three-sentence recap and closing questions from a lesson script, for the note. Empty if the script has none."""
    p = os.path.join(ROOT, "scripts", f"{item_id}.txt")
    if not os.path.exists(p): return "", []
    paras = [x.strip() for x in open(p, encoding="utf-8").read().split("\n\n") if x.strip()]
    paras = [x for x in paras if not x.startswith("#")]
    recap = ""
    for x in paras:
        m = re.match(r"^(?:So, )?(?:in )?three sentences\.\s*", x, re.I)
        if m: recap = x[m.end():]
    tail = []
    for x in reversed(paras):
        if x == "[think]": continue
        if x.startswith("[B]"): tail.append(x[3:].strip())
        else: break
    tail.reverse()
    qs = []
    for q in tail:
        q = re.sub(r"^.{0,60}?\b(?:One|Two|Three|Four|Five|First|Second|Third|Fourth|Fifth|Finally|Last)\b[^:.?]{0,20}:\s*", "", q)
        qs.append(q[:1].upper() + q[1:])
    return recap, (qs if len(qs) >= 2 else [])


def load():
    syl = json.load(open(os.path.join(ROOT, "data", "syllabus.json"), encoding="utf-8"))
    hub = json.load(open(os.path.join(ROOT, "data", "hub.json"), encoding="utf-8"))
    phases, items = [], {}
    for ph in syl["phases"]:
        order = listening_order(ph["items"], ph["n"])
        for it in order: it["_phase"] = ph; items[it["id"]] = it
        phases.append((ph, order))
    # Which lesson each item goes with: the lesson it follows in listening order, its `pairs`, and lessons its text names.
    goes_with = {i: [] for i in items}
    for ph, order in phases:
        cur = None
        for it in order:
            if it["kind"] == "lesson": cur = it["id"]; continue
            if cur and it["kind"] != "review": goes_with[it["id"]].append(cur)
    for it in items.values():
        if it.get("pairs") and it["pairs"] in items: goes_with[it["id"]].append(it["pairs"])
        for ref in re.findall(r"\blessons? (\d\.\d{1,2})\b", it.get("why", "") or ""):
            if ref in items and items[ref]["kind"] == "lesson": goes_with[it["id"]].append(ref)
        goes_with[it["id"]] = [x for x in dict.fromkeys(goes_with[it["id"]]) if x != it["id"]]
    related = {i: [] for i in items}
    for i, ls in goes_with.items():
        for l in ls: related[l].append(i)
    return syl, hub, phases, items, goes_with, related


# ---------- note text ----------

def yaml_val(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, str) else str(v)


def note_path(it):
    if it["kind"] == "paper": return os.path.join(PAPERS, paper_name(it) + ".md")
    return os.path.join(COURSE, phase_name(it["_phase"]), clean(f"{it['id']} {it['title']}") + ".md")


def link(rel, label=None):
    target = rel[:-3].replace(os.sep, "/")
    return f"[[{target}|{label}]]" if label else f"[[{target}]]"


def links_list(it):
    return [f"- [{l['label']}]({l['url']})" for l in it.get("links", [])]


def item_props(it):
    ph = it["_phase"]
    p = {"course-id": it["id"], "kind": KIND_NAME.get(it["kind"], it["kind"]), "track": it["track"], "phase": ph["n"]}
    if it.get("season"): p["podcast"] = f"S{it['season']} E{it['ep']}"
    if it.get("mins"): p["minutes"] = it["mins"]
    if it.get("source"): p["source"] = it["source"]
    for l in it.get("links", []):
        if "doi.org/" in l["url"]: p["doi"] = l["url"].split("doi.org/", 1)[1]; break
    return p


def item_block(it, ctx):
    items, paths, goes_with, related = ctx["items"], ctx["paths"], ctx["goes_with"], ctx["related"]
    ph = it["_phase"]
    L = [f"# {it['id']} {it['title']}", ""]
    meta = [f"{it['track'].capitalize()} {KIND_NAME.get(it['kind'], it['kind'])}",
            link(paths["phase %d" % ph["n"]], "Phase %d" % ph["n"])]
    if it.get("season"): meta.append(f"podcast season {it['season']}, episode {it['ep']}")
    if it.get("mins"): meta.append(f"about {it['mins']} min")
    L += [" · ".join(meta), ""]
    if it.get("source"): L += [f"**{it['source']}**", ""]
    if it.get("season"):
        L += [f'<audio controls preload="none" src="{BASE}/audio/{it["id"]}.mp3"></audio>', "",
              f"[Open the MP3]({BASE}/audio/{it['id']}.mp3)", ""]
    if it.get("sum"): L += [it["sum"], ""]
    if it.get("why"): L += [it["why"], ""]
    if it.get("note"): L += [f"> [!note] {it['note']}", ""]
    if it.get("links"): L += ["**Links**"] + links_list(it) + [""]
    if it["kind"] in ("lesson", "review") and it.get("script"):
        L += [f"[Read the script on GitHub]({REPO}/blob/main/scripts/{it['id']}.txt)", ""]
    if it["kind"] == "lesson":
        recap, qs = script_parts(it["id"])
        if recap: L += ["> [!summary]- The lesson in three sentences (click to open)", f"> {recap}", ""]
        if qs: L += ["**Closing questions**"] + [f"{n}. {q}" for n, q in enumerate(qs, 1)] + [""]
    nlm = it.get("nlm")
    if nlm:
        L += [f"**NotebookLM:** {nlm['format']}, {nlm['length']} length. Paste this into the focus box:", "",
              "```text", nlm["prompt"], "```", ""]
    gw = [x for x in goes_with[it["id"]] if x in paths]
    if gw: L += ["**Goes with:** " + ", ".join(link(paths[x], f"{x} {items[x]['title']}") for x in gw), ""]
    rel = [x for x in related[it["id"]] if x in paths]
    if rel:
        L += ["**Papers and listening for this lesson**"]
        L += [f"- {link(paths[x], items[x]['id'] + ' ' + items[x]['title'])} ({KIND_NAME.get(items[x]['kind'])}, "
              f"{items[x]['track']})" for x in rel] + [""]
    order = ctx["order"]
    k = order.index(it["id"])
    nav = []
    if k > 0: nav.append("Previous: " + link(paths[order[k - 1]], f"{order[k-1]} {items[order[k-1]]['title']}"))
    if k + 1 < len(order): nav.append("Next: " + link(paths[order[k + 1]], f"{order[k+1]} {items[order[k+1]]['title']}"))
    if nav: L += [" · ".join(nav), ""]
    return "\n".join(L).rstrip()


def phase_block(ph, order, ctx):
    paths, items = ctx["paths"], ctx["items"]
    L = [f"# Phase {ph['n']}: {ph['title']}", "", f"**Goal:** {ph['goal']}", "",
         link(paths["map"], "Course map"), "", "In listening order:", ""]
    for it in order:
        ep = f"S{it['season']} E{it['ep']} · " if it.get("season") else ""
        L.append(f"- {ep}{link(paths[it['id']], it['id'] + ' ' + it['title'])} ({it['track']} "
                 f"{KIND_NAME.get(it['kind'], it['kind'])}{', about %d min' % it['mins'] if it.get('mins') else ''})")
    return "\n".join(L)


def map_block(syl, hub, phases, ctx):
    paths = ctx["paths"]
    L = ["# DNA computing course", "",
         f"[Course hub]({hub['url']}) · [Podcast page]({syl['podcast']['page']['url']}) · "
         f"Feed: `{syl['podcast']['feed']['url']}`", ""]
    for ph, order in phases:
        n_l = sum(1 for it in order if it["kind"] == "lesson")
        key, label = "phase %d" % ph["n"], "Phase %d: %s" % (ph["n"], ph["title"])
        L.append(f"- {link(paths[key], label)}: {ph['goal']} "
                 f"({len(order)} items, {n_l} lessons)")
    L += ["", "Papers live in the vault's Papers folder, so papers from outside the course can sit beside them."]
    return "\n".join(L)


START_HERE = """# Start here

This vault is for the whole PhD. Folders:

- **DNA computing course**: one note per lesson and listening item, one note per phase, and the Course map. Built from
  the course and updated when it changes.
- **Papers**: one note per paper. The course's papers are already here, linked to their lessons. Add other papers the
  same way, one note each.
- **Ideas**: one short note per idea, with a link to the lesson or paper that sparked it.

In the course and paper notes, the part between the two hidden course markers is rewritten when the course is updated.
Write under "My notes", or anywhere outside that part, and it is never touched. You can rename or move any note.
"""


def new_note(props, block):
    fm = ["---"] + [f"{k}: {yaml_val(v)}" for k, v in props.items()] + ["---"]
    return "\n".join(fm) + "\n" + START + "\n" + block + "\n" + END + "\n\n## My notes\n\n"


def merge(text, props, block):
    """The note's text with its course block and owned frontmatter keys replaced. None if the markers are missing."""
    if START.split(".")[0] not in text or END not in text: return None
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    head, body = (m.group(1).split("\n"), text[m.end():]) if m else ([], text)
    out, seen = [], set()
    for line in head:
        k = line.split(":", 1)[0].strip()
        if k in OWNED_KEYS and not line.startswith((" ", "-")):
            if k in props and k not in seen: out.append(f"{k}: {yaml_val(props[k])}"); seen.add(k)
            continue
        out.append(line)
    out += [f"{k}: {yaml_val(v)}" for k, v in props.items() if k not in seen]
    s = body.index(START.split(".")[0]); s = body.rfind("\n", 0, s) + 1
    e = body.index(END, s) + len(END)
    body = body[:s] + START + "\n" + block + "\n" + END + body[e:]
    return "---\n" + "\n".join(out) + "\n---\n" + body


def course_id(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m: return None
    for line in m.group(1).split("\n"):
        if line.startswith("course-id:"): return line.split(":", 1)[1].strip().strip('"')
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--vault", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    syl, hub, phases, items, goes_with, related = load()

    existing = {}                                          # course-id -> path, wherever Alex has moved the note
    for dp, ds, fs in os.walk(a.vault):
        ds[:] = [d for d in ds if not d.startswith(".")]   # skip .obsidian and .trash
        for f in fs:
            if f.endswith(".md"):
                p = os.path.join(dp, f)
                with open(p, encoding="utf-8", errors="replace") as fh: cid = course_id(fh.read(4096).replace("\r\n", "\n"))
                if cid: existing[cid] = os.path.relpath(p, a.vault)

    paths = {"map": existing.get("map", os.path.join(COURSE, "Course map.md"))}
    for ph, order in phases:
        key = f"phase {ph['n']}"
        paths[key] = existing.get(key, os.path.join(COURSE, phase_name(ph) + ".md"))
        for it in order: paths[it["id"]] = existing.get(it["id"], note_path(it))
    ctx = {"items": items, "paths": paths, "goes_with": goes_with, "related": related,
           "order": [it["id"] for _, order in phases for it in order]}

    notes = [("map", {"course-id": "map", "kind": "course map"}, map_block(syl, hub, phases, ctx))]
    for ph, order in phases:
        notes.append((f"phase {ph['n']}", {"course-id": f"phase {ph['n']}", "kind": "phase", "phase": ph["n"]},
                      phase_block(ph, order, ctx)))
        notes += [(it["id"], item_props(it), item_block(it, ctx)) for it in order]

    made, changed, same, skipped = [], [], 0, []
    for cid, props, block in notes:
        p = os.path.join(a.vault, paths[cid])
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh: old = fh.read().replace("\r\n", "\n")
            if course_id(old) != cid: skipped.append(f"{paths[cid]} (a note of yours already has this name)"); continue
            new = merge(old, props, block)
            if new is None: skipped.append(f"{paths[cid]} (its course markers were removed)"); continue
            if new == old: same += 1; continue
            changed.append(paths[cid])
        else:
            new = new_note(props, block); made.append(paths[cid])
        if not a.dry_run:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(new)

    once = os.path.join(a.vault, "Start here.md")
    if not a.dry_run:
        if not os.path.exists(once):
            with open(once, "w", encoding="utf-8", newline="\n") as f: f.write(START_HERE)
            made.append("Start here.md")
        os.makedirs(os.path.join(a.vault, "Ideas"), exist_ok=True)

    gone = sorted(set(existing) - {cid for cid, _, _ in notes})
    print(f"new {len(made)}, updated {len(changed)}, unchanged {same}, skipped {len(skipped)}, "
          f"no longer in the course {len(gone)}{' (dry run, nothing written)' if a.dry_run else ''}")
    for x in changed: print("  updated:", x)
    for x in skipped: print("  skipped:", x)
    for x in gone: print("  no longer in the course, left as is:", existing[x])


if __name__ == "__main__":
    main()
