# Split site/publish_files.json into hub publishes that each fit the artifact tool's 64 MB cap.
# Prints JSON {"page": ..., "batches": [{published_path: repo_path}, ...]}: publish the page with batch 0, then each later
# batch to the same artifact URL. Files left out of a publish are kept. Optional argument: the byte limit (default 58 MB).
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 58_000_000

files = json.load(open(os.path.join(ROOT, "site/publish_files.json")))
page = [f for f in files if f["as"] == "index.html"][0]
rest = sorted((f for f in files if f["as"] != "index.html"), key=lambda f: (f["as"].startswith("audio/"), f["as"]))  # scripts first

batches, cur, size = [], {}, os.path.getsize(page["path"])
for f in rest:
    s = os.path.getsize(f["path"])
    if cur and size + s > LIMIT:
        batches.append(cur)
        cur, size = {}, 0
    cur[f["as"]] = os.path.relpath(f["path"], ROOT)
    size += s
if cur:
    batches.append(cur)

print(json.dumps({"page": os.path.relpath(page["path"], ROOT), "batches": batches}))
for i, b in enumerate(batches):
    print(i, len(b), "files", round(sum(os.path.getsize(os.path.join(ROOT, p)) for p in b.values()) / 1e6, 1), "MB", file=sys.stderr)
