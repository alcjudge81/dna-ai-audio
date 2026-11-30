"""Build the desk-lab notebooks from labs/_src/<id>.py, and optionally run each one top to bottom.

Source format (one file per lab): '# %%' starts a code cell, '# %% [markdown]' a markdown cell whose lines start with '# '.
Inside a code cell, lines between '#<ref' and '#>' go only into reference.ipynb (the worked version), and lines between
'#<start' and '#>' go only into starter.ipynb (what Alex builds from, with Claude). A lab with no '#<ref' block gets only a starter.

  python3 engine/build_labs.py            # write labs/<id>/starter.ipynb (and reference.ipynb)
  python3 engine/build_labs.py --run      # also execute every notebook top to bottom, in its own folder, without saving outputs
  python3 engine/build_labs.py --run 4.10 # build all, run only the named labs
"""
import glob, os, sys, time
import nbformat
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LABS = f"{ROOT}/labs"


def parse(path):
    cells, cur = [], None
    for line in open(path, encoding="utf-8").read().splitlines():
        if line.startswith("# %%"):
            cur = {"md": "[markdown]" in line, "lines": []}; cells.append(cur); continue
        if cur is not None: cur["lines"].append(line)
    return cells


def variant(lines, keep):          # keep = "ref" or "start"
    out, mode = [], None
    for l in lines:
        s = l.strip()
        if s in ("#<ref", "#<start"): mode = s[2:]; continue
        if s == "#>" and mode: mode = None; continue
        if mode is None or mode == keep: out.append(l)
    return out


def build(src):
    lab = os.path.basename(src)[:-3]
    cells = parse(src)
    has_ref = any(l.strip() == "#<ref" for c in cells for l in c["lines"])
    made = []
    for kind in (["start", "ref"] if has_ref else ["start"]):
        nb = nbformat.v4.new_notebook()
        nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                       "language_info": {"name": "python"}}
        for c in cells:
            if c["md"]:
                text = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in c["lines"]).strip()
                if kind == "ref": text = text.replace("(starter)", "(reference)")
                nb.cells.append(nbformat.v4.new_markdown_cell(text))
            else:
                code = "\n".join(variant(c["lines"], kind)).strip()
                if code: nb.cells.append(nbformat.v4.new_code_cell(code))
        for i, c in enumerate(nb.cells): c.id = f"cell{i:03d}"      # deterministic ids, so a rebuild with no change gives no diff
        os.makedirs(f"{LABS}/{lab}", exist_ok=True)
        out = f"{LABS}/{lab}/{'starter' if kind == 'start' else 'reference'}.ipynb"
        nbformat.write(nb, out); made.append(out)
    prompt = f"{LABS}/_src/{lab}.prompt.md"          # the ready-to-paste Claude Code prompt = lab-specific part + shared rules
    if os.path.exists(prompt):
        text = open(prompt, encoding="utf-8").read().strip() + "\n" + open(f"{LABS}/_src/prompt_common.md", encoding="utf-8").read()
        open(f"{LABS}/{lab}/PROMPT.md", "w", encoding="utf-8").write(text)
    return made


def run(path, timeout=1800):
    from nbclient import NotebookClient
    nb = nbformat.read(path, as_version=4)
    t0 = time.time()
    NotebookClient(nb, timeout=timeout, kernel_name="python3", resources={"metadata": {"path": os.path.dirname(path)}}).execute()
    return time.time() - t0


if __name__ == "__main__":
    args = sys.argv[1:]; do_run = "--run" in args; only = [a for a in args if not a.startswith("--")]
    built = []
    for src in sorted(glob.glob(f"{LABS}/_src/*.py"), key=lambda p: [int(x) for x in os.path.basename(p)[:-3].split(".")]):
        built += build(src)
    print("built:", len(built), "notebooks")
    if do_run:
        fails = 0
        for nbp in built:
            lab = os.path.basename(os.path.dirname(nbp))
            if only and lab not in only: continue
            try:
                print(f"ran {lab}/{os.path.basename(nbp)} top to bottom in {run(nbp):.0f} s", flush=True)
            except Exception as e:
                fails += 1; print(f"FAILED {lab}/{os.path.basename(nbp)}: {str(e)[-1500:]}", flush=True)
        sys.exit(1 if fails else 0)
