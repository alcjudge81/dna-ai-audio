"""The one listening order for the course, shared by the podcast feed (build_feed.py) and the course hub (build_hub.py),
so the two always list items in the same order and with the same season and episode numbers."""
import os


def listening_order(items, phase_n):
    """Feed order for one phase. Lessons, labs and core items keep syllabus order. A depth item that is not a lesson
    (paper, podcast, video, book) moves up to sit right after the block it pairs with: the lesson (or core item) named in
    its `pairs`, plus the core items that follow that lesson. A depth item whose pair is in another phase stays where the
    syllabus puts it, at the end of its own phase. Depth lessons stay put because their quick recall answers the lesson
    before them in syllabus order. A phase review (kind "review") always comes last in its phase, after any depth lessons,
    because it asks the questions those lessons left unanswered."""
    reviews = [it for it in items if it["kind"] == "review"]
    items = [it for it in items if it["kind"] != "review"]
    def movable(it):
        return it["track"] == "depth" and it["kind"] not in ("lesson", "lab") and it.get("pairs") \
            and it["pairs"].split(".")[0] == str(phase_n)
    blocks, rest = [], []                      # blocks: lists starting at a core lesson
    for it in items:
        if it["track"] == "core" and it["kind"] == "lesson": blocks.append([it])
        elif it["track"] == "core" and blocks: blocks[-1].append(it)
        elif it["track"] == "core": blocks.append([it])
        elif not movable(it): rest.append(it)
    home = {it["id"]: b for b in blocks for it in b}
    extras = {id(b): [] for b in blocks}
    for it in items:
        if movable(it):
            if it["pairs"] in home: extras[id(home[it["pairs"]])].append(it)
            else: rest.append(it)
    out = [x for b in blocks for x in b + extras[id(b)]]
    rest_ids = {it["id"] for it in rest}
    return out + [it for it in items if it["id"] in rest_ids] + reviews


def episodes(phases, root):
    """Every phase's items in listening order, each phase as (phase, items). Items with rendered audio get "season" and
    "ep" set: season = phase (phases 0 and 1 share season 1), ep = position among that season's episodes with audio."""
    out, season_n = [], {}
    for ph in phases:
        order = listening_order(ph["items"], ph["n"])
        assert sorted(i["id"] for i in order) == sorted(i["id"] for i in ph["items"])
        for it in order:
            it.pop("season", None); it.pop("ep", None)
            if not (os.path.exists(f"{root}/audio/{it['id']}.mp3") and os.path.exists(f"{root}/audio/{it['id']}.json")): continue
            season = max(1, ph["n"]); season_n[season] = season_n.get(season, 0) + 1
            it["season"], it["ep"] = season, season_n[season]
        out.append((ph, order))
    return out
