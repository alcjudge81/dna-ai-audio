# %% [markdown]
# # Desk lab 7 (6.6): the capstone memo (starter)
#
# **Goal.** Two pages arguing for one architecture from lesson 6.2: the workload it targets, a resource estimate using the
# thirteen-question scorecard from lesson 2.10, the first experiment, and three kill criteria. Then a fresh Claude session reviews
# it as a sceptical computer architect. About three hours.
#
# **What is in this notebook.** Most of this lab is writing, which happens in `labs/_work/6.6-memo.md` (ignored by git: this
# repository is public). The notebook does the arithmetic, so the numbers in the memo are computed rather than asserted: the
# cost model from lesson 6.4 (dollars and seconds per useful operation), a sensitivity check on it, and the scorecard table
# ready to paste.
#
# **How to work.** Open Claude Code in the `labs` folder and paste `6.6/PROMPT.md`.

# %%
import os, numpy as np, matplotlib.pyplot as plt
import sys; sys.path.insert(0, "..")
import dnalab
WORK = dnalab.WORK; MEMO = os.path.join(WORK, "6.6-memo.md")

# %% [markdown]
# ## 1. Pick the architecture and the workload
# One route from lesson 6.2 (train in software and run in chemistry; the tube in the training loop; learning rules in the
# chemistry; computing centred on storage; evolution and selection; the answer as the equilibrium; space as the road surface),
# and one workload it would actually serve. Then the test from that lesson: which step is the molecular step, and in the
# all-electronic version of the system, is that step the bottleneck? If it is not, stop and pick again.

# %%
CHOICE = {
    "route": "",           # e.g. "four: computing centred on storage, on top of seven: compartments"
    "workload": "",        # the job it does, concretely, with a size
    "molecular step": "",
    "why it is the bottleneck electronically": "",
    "who else is doing this": "",
}
for k, v in CHOICE.items(): print(f"{k}: {v or '(not decided yet)'}")

# %% [markdown]
# ## 2. Build: the cost model from lesson 6.4
# Two terms: cost per cycle (reagents, robot time, elapsed minutes, times the number of cycles) and cost per molecule (what the
# molecules cost, divided by how many useful operations each performs before it is spent), plus reading and writing at the two
# ends. Divide by useful operations for dollars per operation and seconds per operation. Fill in `DESIGN` with your own numbers
# and say where each came from; the values below are placeholders, not measured figures.

# %%
DESIGN = dict(
    n_strands=1_000,            # distinct species in the design
    copies_per_strand=1e12,     # molecules of each
    dollar_per_strand=15.0,     # synthesis, per species (source: ?)
    reuses=1,                   # times each strand does useful work before it is spent (heat recharge: lesson 5.10 reports at least 16)
    cycles=20,                  # clock ticks in one run
    seconds_per_cycle=120.0,    # lesson 6.4: minutes per tick
    dollar_per_cycle=3.0,       # reagents and robot time per tick
    write_dollar=0.0, write_seconds=3 * 24 * 3600.0,     # synthesis delay, if it is on the critical path
    read_dollar=50.0, read_seconds=6 * 3600.0,           # sequencing, or fluorescence: much cheaper and faster
    ops_per_cycle=1e6,          # useful molecular operations per tick: the number to defend
)
#<ref
def cost_model(d):
    strands = d["n_strands"] * d["dollar_per_strand"]
    dollars = strands / max(d["reuses"], 1) + d["cycles"] * d["dollar_per_cycle"] + d["write_dollar"] + d["read_dollar"]
    seconds = d["cycles"] * d["seconds_per_cycle"] + d["write_seconds"] + d["read_seconds"]
    ops = d["cycles"] * d["ops_per_cycle"]
    return {"dollars": dollars, "seconds": seconds, "ops": ops, "dollars_per_op": dollars / ops, "seconds_per_op": seconds / ops}
#>
#<start
cost_model = None   # Build: cost_model(d) -> dict with dollars, seconds, ops, dollars_per_op, seconds_per_op
#>
if cost_model is None:
    print("Not built yet: write cost_model, then re-run.")
else:
    c = cost_model(DESIGN)
    print(f"one run: ${c['dollars']:,.0f} and {c['seconds'] / 3600:,.1f} hours for {c['ops']:.1e} useful operations")
    print(f"  ${c['dollars_per_op']:.2e} per operation, {c['seconds_per_op']:.2e} seconds per operation")
    print(f"  for comparison, state the chip number you are beating and where it came from, rather than assuming one")

# %% [markdown]
# ## 3. Sensitivity: what would have to change by how much?
# A resource estimate is only an argument if it says which assumption carries it. Sweep the three you are least sure of.

# %%
if cost_model is not None:
    fig, ax = plt.subplots(1, 3, figsize=(10, 3))
    for a, (key, values, label) in zip(ax, [
            ("reuses", [1, 2, 4, 8, 16, 64], "times each strand is reused"),
            ("ops_per_cycle", [1e4, 1e5, 1e6, 1e7, 1e8], "useful operations per cycle"),
            ("dollar_per_strand", [1, 5, 15, 50], "dollars per species")]):
        y = [cost_model(dict(DESIGN, **{key: v}))["dollars_per_op"] for v in values]
        a.plot(values, y, "o-"); a.set_xscale("log"); a.set_yscale("log"); a.set_xlabel(label); a.set_ylabel("$ per operation")
    plt.tight_layout(); plt.show()
    base = cost_model(DESIGN)["dollars_per_op"]
    for key in ("reuses", "ops_per_cycle", "dollar_per_strand", "cycles"):
        hi = cost_model(dict(DESIGN, **{key: DESIGN[key] * 10}))["dollars_per_op"]
        print(f"ten times the {key}: cost per operation moves by a factor of {hi / base:.2f}")

# %% [markdown]
# ## 4. Build: the scorecard rows
# The thirteen questions of lesson 2.10, in the same order: signal (carrier, primitive operations, gain, fan-out), wiring
# (how a signal reaches one place and not another, and how many places there can be), budget (time, energy, density, error rate,
# parallelism), and living with it (input and output cost, reprogramming and reuse, cost to make). Answer each for your
# architecture, in one line, with a number wherever you can and the word "unknown" where you cannot: the unknowns are the memo's
# real content. `scorecard_table(rows)` writes them as a Markdown table for the memo.

# %%
ROWS = [("1 signal carrier", ""), ("2 primitive operations", ""), ("3 gain and restoration", ""), ("4 fan-out", ""),
        ("5 wiring and address space", ""), ("6 time per operation", ""), ("7 energy per operation", ""), ("8 density", ""),
        ("9 error rate", ""), ("10 parallelism", ""), ("11 input and output cost", ""), ("12 reprogramming and reuse", ""),
        ("13 cost to make", "")]
#<ref
def scorecard_table(rows):
    return "| Question | This architecture |\n|---|---|\n" + "".join(f"| {q} | {a or '**unknown**'} |\n" for q, a in rows)
#>
#<start
scorecard_table = None   # Build: scorecard_table(rows) -> a Markdown table as a string
#>
if scorecard_table is not None: print(scorecard_table(ROWS))

# %% [markdown]
# ## 5. The first experiment and three kill criteria
# The first experiment is the one that could kill the idea soonest and cheapest, and lesson 6.5's advice is to build the
# measurement first. Each kill criterion is a number, measured by a named method, by a date: "if X is worse than Y when measured
# by Z, I stop."

# %%
EXPERIMENT = {"question it answers": "", "what is measured, and how": "", "cost and elapsed time": "",
              "what result would encourage me": "", "what result would stop me": ""}
KILL = [{"quantity": "", "threshold": "", "measured by": "", "by when": ""} for _ in range(3)]

# %% [markdown]
# ## 6. Write the memo
# This assembles what you have filled in, with the computed numbers, into `labs/_work/6.6-memo.md`. Then write the prose around
# it: two pages, no more. Then open a fresh Claude session and paste the review prompt that this cell also writes.

# %%
def build_memo():
    c = cost_model(DESIGN) if cost_model else None
    parts = ["# Architecture memo (draft)\n", "## The proposal\n"]
    parts += [f"- **{k}**: {v or '(not decided yet)'}\n" for k, v in CHOICE.items()]
    parts += ["\n## Resource estimate\n"]
    if c:
        parts += [f"- ${c['dollars']:,.0f} and {c['seconds'] / 3600:,.1f} hours per run, {c['ops']:.1e} useful operations\n",
                  f"- ${c['dollars_per_op']:.2e} and {c['seconds_per_op']:.2e} seconds per useful operation\n",
                  f"- assumptions: {', '.join(f'{k} = {v:g}' if isinstance(v, (int, float)) else f'{k} = {v}' for k, v in DESIGN.items())}\n"]
    else:
        parts += ["- (cost model not built yet)\n"]
    parts += ["\n## Scorecard\n\n" + (scorecard_table(ROWS) if scorecard_table else "(not built yet)\n")]
    parts += ["\n## First experiment\n"] + [f"- **{k}**: {v or '(blank)'}\n" for k, v in EXPERIMENT.items()]
    parts += ["\n## Kill criteria\n"] + [f"- {k['quantity'] or '(blank)'}: stop if worse than {k['threshold'] or '(blank)'}, "
                                         f"measured by {k['measured by'] or '(blank)'}, by {k['by when'] or '(blank)'}\n" for k in KILL]
    open(MEMO, "w").write("".join(parts))
    return MEMO

print("wrote", build_memo())
REVIEW_PROMPT = """You are a sceptical computer architect reviewing a two-page memo that proposes a molecular computing
architecture. You have built real machines and you have seen many proposals that quietly assume away their hardest step. Read the
memo below and answer in this order. (1) In one sentence, what is being proposed, and which step is molecular? (2) In the
all-electronic version of this system, is that step the bottleneck? Show the arithmetic if you can, and say what number you would
need to settle it. (3) Attack the resource estimate: which single assumption carries the result, and what would the cost per
operation be if that assumption were ten times worse? (4) Name every row of the scorecard marked unknown that could sink the
proposal, in the order you would resolve them. (5) Is the first experiment the cheapest one that could kill the idea? If not,
propose a cheaper one. (6) Are the kill criteria real, that is, a number, a method and a date, such that the author would
actually stop? Rewrite any that are not. (7) Finish with the two questions you would ask the author in person. Be specific and
quantitative. Do not be encouraging: if it does not add up, say so."""
open(os.path.join(WORK, "6.6-review-prompt.md"), "w").write(REVIEW_PROMPT + "\n\n---\n\n(Paste the memo below this line.)\n")
print("review prompt written to", os.path.join(WORK, "6.6-review-prompt.md"))
