"""Render every script whose MP3 is missing or out of date, in syllabus order. Safe to start twice (lock file). Stop with a STOP_RENDER file.

An MP3 is up to date when its .json sidecar holds a spoken_sha256 equal to the SHA-256 of the script after engine/lexicon.tsv is
applied (tts_lib.spoken_sha256). So a lexicon change re-renders exactly the lessons whose spoken text it changes, and an edit
that changes nothing spoken (line wrapping, '#' notes) re-renders nothing. File times are not used.

  python3 engine/render_queue.py              render everything out of date (the normal loop)
  python3 engine/render_queue.py --dry-run    list what would render, and why; renders nothing
  python3 engine/render_queue.py --stamp ID   record the current spoken hash for an existing MP3 without rendering
                                              (only when the existing audio is known to be right, e.g. a hash-format change)
"""
import os, sys, time, glob, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import tts_lib
LOCK = ROOT + "/.render.lock"
def key(p):
    try: a, b = os.path.basename(p)[:-4].split(".")[:2]; return (int(a), int(b))
    except Exception: return (99, 0)
def stale(p, m, rules):
    """Why the MP3 for script p needs rendering, or None if it is up to date."""
    if not os.path.exists(m): return "no mp3"
    try: rec = json.load(open(m[:-4] + ".json")).get("spoken_sha256")
    except Exception: return "no sidecar"
    if not rec: return "no spoken hash in sidecar"
    return None if rec == tts_lib.spoken_sha256(p, rules) else "spoken text changed (script or lexicon)"
def todo():
    out, rules = [], tts_lib.load_lexicon()
    for p in sorted(glob.glob(ROOT + "/scripts/*.txt"), key=key):
        m = ROOT + "/audio/" + os.path.basename(p)[:-4] + ".mp3"
        if os.path.exists(p + ".failed"): continue
        why = stale(p, m, rules)
        if why: out.append((p, m, why))
    return out
def stamp(i):
    p, side = f"{ROOT}/scripts/{i}.txt", f"{ROOT}/audio/{i}.json"
    if not (os.path.exists(p) and os.path.exists(f"{ROOT}/audio/{i}.mp3") and os.path.exists(side)): sys.exit(f"{i}: needs a script, an MP3 and a sidecar")
    info = json.load(open(side)); info.pop("script_sha256", None); info["spoken_sha256"] = tts_lib.spoken_sha256(p)
    json.dump(info, open(side, "w")); print(i, "stamped", info["spoken_sha256"][:12])
if __name__ == "__main__":
    if "--dry-run" in sys.argv:
        t = todo(); [print(os.path.basename(p)[:-4], "-", why) for p, m, why in t]; print(len(t), "to render"); sys.exit(0)
    if "--stamp" in sys.argv:
        for i in sys.argv[sys.argv.index("--stamp") + 1:]: stamp(i)
        sys.exit(0)
    if os.path.exists(LOCK):
        try:
            os.kill(int(open(LOCK).read().strip()), 0); print("renderer already running"); sys.exit(0)
        except Exception: pass
    open(LOCK, "w").write(str(os.getpid()))
    idle, limit = 0, int(os.environ.get("IDLE_POLLS", "60"))
    log = open(ROOT + "/render.log", "a")
    while idle < limit and not os.path.exists(ROOT + "/STOP_RENDER"):
        t = todo()
        if not t: idle += 1; time.sleep(30); continue
        idle = 0; p, m, why = t[0]
        try:
            info = tts_lib.render(p, m, track=os.path.basename(p)[:-4])  # writes the sidecar, including spoken_sha256
            log.write(json.dumps({"id": os.path.basename(p)[:-4], "why": why, **info}) + "\n")
        except Exception as e:
            open(p + ".failed", "w").write(repr(e)); log.write(f"FAILED {p}: {e!r}\n")
        log.flush()
    try: os.remove(LOCK)
    except Exception: pass
