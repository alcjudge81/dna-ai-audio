# Desk labs

Seven labs you do at a desk with Claude Code as pair programmer. Labs 1 to 5 build a BINND-style binding model step by step,
from a first training loop to running the released BINND model; lab 6 trains a reaction network by gradient descent; lab 7 is the
capstone memo. Each folder holds:

- `PROMPT.md`: paste it into Claude Code as your first message. It sets the lab's steps and how Claude should work with you.
- `starter.ipynb`: the notebook you build in. It runs top to bottom as it stands; cells marked **Build** are yours to write with
  Claude, and until you do, the cells after them print a reminder instead of failing.
- `reference.ipynb` (labs 1, 2, 3, 4 and 6): a worked version, for comparing afterwards.

| Lab | Lesson | Time | What you build |
|---|---|---|---|
| 1 | 4.9 | 75 min | A first training loop, then three ways to break it |
| 2 | 4.10 | 2 h | A mini-BINND on simulated labels, against two baselines |
| 3 | 4.11 | 2 h | A reviewer's evaluation: held-out baits, leakage, calibration, an ablation over five seeds |
| 4 | 4.12 | 90 min | Hyperparameter search with early stopping, then a model a quarter of the size |
| 5 | 4.13 | 2 h | The real BINND: clone it, run it on a 26 by 96 matrix, reproduce one figure |
| 6 | 4.15 (depth) | 2.5 h | A winner-take-all reaction network, simulated, then trained through the simulation |
| 7 | 6.6 | 3 h | The capstone memo, a cost model, and a sceptical review |

## Set up once

```
git clone https://github.com/alcjudge81/dna-ai-audio.git
cd dna-ai-audio
python3 -m venv .venv && source .venv/bin/activate
pip install -r labs/requirements.txt
cd labs && claude
```

Then paste the lab's `PROMPT.md`. Everything runs on a laptop CPU; the longest notebook takes about five minutes.

## Keep your own work private

This repository is public. Your notebooks' outputs, results log and memo belong in `labs/_work/` (ignored by git), or in a copy
of the notebook saved there. Do not commit them.

## For maintainers

Notebooks and prompts are generated: edit `labs/_src/<id>.py` (notebook source; `#<ref` and `#<start` blocks mark what differs
between the reference and the starter) and `labs/_src/<id>.prompt.md`, then run `python3 engine/build_labs.py --run`, which
rebuilds every notebook and prompt and runs each notebook top to bottom. `dnalab.py` holds the finished pieces of labs 1 and 2
that later labs import.
