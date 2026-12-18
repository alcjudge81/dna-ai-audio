"""Build site/index.html (the hub), data/syllabus.json and briefs.md from the syllabus and whatever scripts and audio exist."""
import json, os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from syllabus_data import PHASES, NLM_BACKGROUND
from briefs_data import BRIEFS, STYLE
from listening import episodes
stats = {"lessons": 0, "scripts": 0, "audio": 0}
for ph in PHASES:
    for it in ph["items"]:
        if it["kind"] not in ("lesson", "review"): continue
        stats["lessons"] += 1
        it["script"] = os.path.exists(f"{ROOT}/scripts/{it['id']}.txt"); stats["scripts"] += it["script"]
        side = f"{ROOT}/audio/{it['id']}.json"
        it["audio"] = os.path.exists(f"{ROOT}/audio/{it['id']}.mp3") and os.path.exists(side); stats["audio"] += it["audio"]
        if it["audio"]: it["mins"] = max(1, round(json.load(open(side))["seconds"] / 60))
# The podcast's public page and feed (GitHub Pages, built from main; same BASE as build_feed.py). Both opened 11 Dec 2026.
# Apple steps are from Apple's support pages, opened 11 Dec 2026: support.apple.com/guide/iphone/iph19bb8e705/ios ("Add shows by URL")
# and support.apple.com/guide/podcasts/podf17151dc/mac.
BASE = "https://alcjudge81.github.io/dna-ai-audio"
PODCAST = {"page": {"label": "Podcast page", "url": f"{BASE}/", "check": "opened", "on": "11 Dec"},
           "feed": {"label": "Feed address", "url": f"{BASE}/feed.xml", "check": "opened", "on": "11 Dec"}}
# The hub lists items in the feed's listening order (engine/listening.py), with the same season and episode numbers;
# data/syllabus.json keeps syllabus order.
ordered = [dict(ph, items=items) for ph, items in episodes(PHASES, ROOT)]
data = {"updated": datetime.date.today().isoformat(), "nlm_background": NLM_BACKGROUND, "podcast": PODCAST, "phases": PHASES}
json.dump(data, open(f"{ROOT}/data/syllabus.json", "w"), indent=1, ensure_ascii=False)
tpl = open(f"{HERE}/index.template.html", encoding="utf-8").read()
hub = dict(data, phases=ordered)
open(f"{ROOT}/site/index.html", "w", encoding="utf-8").write(tpl.replace("__DATA__", json.dumps(hub, ensure_ascii=False).replace("</", "<\\/")))
with open(f"{ROOT}/briefs.md", "w", encoding="utf-8") as f:
    f.write("# Lesson briefs\n\n```\n" + STYLE.strip() + "\n```\n")
    for ph in PHASES:
        f.write(f"\n## Phase {ph['n']}: {ph['title']}\n")
        for it in ph["items"]:
            if it["id"] in BRIEFS: f.write(f"\n### {it['id']} {it['title']} ({it['track']}, about {it['mins']} min)\n\n{BRIEFS[it['id']]}\n")
files = [{"as": "index.html", "path": f"{ROOT}/site/index.html"}]
for ph in ordered:
    for it in ph["items"]:
        if it.get("script"): files.append({"as": f"scripts/{it['id']}.txt", "path": f"{ROOT}/scripts/{it['id']}.txt"})
        if it.get("audio"): files.append({"as": f"audio/{it['id']}.mp3", "path": f"{ROOT}/audio/{it['id']}.mp3"})
json.dump(files, open(f"{ROOT}/site/publish_files.json", "w"))
print("hub built:", stats, "| files to publish:", len(files))
