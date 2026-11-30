# %% [markdown]
# # Desk lab 5 (4.13): the real thing (starter)
#
# **Goal.** Clone the BINND repository (github.com/dna-storage/BINND, MIT licence), build its environment, run the released model
# on a 26 by 96 matrix of bait-prey pairs, reproduce one evaluation figure on a subset of the public dataset, and list every
# discrepancy you find. About two hours. A laptop CPU is enough for the matrix and a subset; use NC State cluster GPUs for more.
#
# **What was checked (30 Nov 2026).** The repository page and `modelcard.md` were opened, and the repository was cloned. The
# README's route to an environment is `make init` once (it creates a Conda environment and installs the project), then
# `conda activate BINND`; a Dockerfile is the alternative. The clone holds the network code (`src/networks/cnn.py`, classes
# `BINND` and `BINNDLite`), released weights (`inference_demo/BINND.pt` and `BINNDLite.pt`, 4,467,969 and 1,092,225 parameters,
# matching the paper), a demonstration script (`inference_demo/sample_inference.py`), a demo dataset (`data/demo/`: train, val
# and test files of 800,000, 100,000 and 100,000 pairs, columns Seq1, Seq2, Label) and a million perfect-complement pairs
# (`data/perfect_complementary_sequences/test.csv`). The networks are plain PyTorch, so the labs environment can run them; the
# Conda environment matters if you use BINND's own training scripts. Not checked: what the Zenodo record behind the README's DOI
# badge (doi.org/10.5281/zenodo.19488794) holds, and how the demo files relate to the full 144.6-million-pair dataset. The model
# card reports 83 percent accuracy and an ROC area of 0.88 on about 14.5 million test pairs.
#
# **How to work.** Open Claude Code in the `labs` folder and paste `4.13/PROMPT.md`. Until you build `binnd_predict` and
# `load_public_subset`, this notebook uses clearly labelled stand-ins (your mini-BINND from lab 2, and lab 3's simulated data), so
# every cell runs; nothing from a stand-in counts as a BINND result.

# %%
import os, subprocess, numpy as np, torch, matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score, roc_curve
import sys; sys.path.insert(0, "..")
import dnalab
WORK = dnalab.WORK; BINND_DIR = os.path.join(WORK, "BINND")

def ready(*things):
    if any(t is None for t in things):
        print("Not built yet: using the stand-in. Build the cell above to use BINND itself."); return False
    return True

# %% [markdown]
# ## 1. Clone the repository and build its environment
# This cell clones into `labs/_work/BINND` (ignored by git) if it is not there. Building the environment is a terminal job, not a
# notebook one: with Claude, follow the README (`make init`, then `conda activate BINND`), and note anything that fails. Then
# confirm, and write down here: where the released weights are, what input the inference demo expects (orientation and
# encoding), what the demo data is, and what the Zenodo record holds.

# %%
if not os.path.isdir(BINND_DIR):
    try:
        r = subprocess.run(["git", "clone", "--depth", "1", "https://github.com/dna-storage/BINND.git", BINND_DIR],
                           capture_output=True, text=True, timeout=300)
        print("cloned" if r.returncode == 0 else f"clone failed: {r.stderr.strip()[-300:]}")
    except Exception as e:
        print("clone failed:", e)
print("BINND repository present:", os.path.isdir(BINND_DIR))
if os.path.isdir(BINND_DIR): print(sorted(os.listdir(BINND_DIR)))
found = {"weights": "", "inference input format": "", "demo data is": "", "Zenodo record holds": "", "environment notes": ""}

# %% [markdown]
# ## 2. The 26 by 96 matrix
# BINND's showcase was a 26 by 96 bait-prey network (lesson 4.2). Here: 26 baits, every two differing in at least 10 of 20
# positions, against 96 preys: each bait's perfect partner, each bait's partner with 3 mutations, 22 partners with 6 mutations,
# and 22 random strands. 2,496 pairs, written to `labs/_work/matrix_26x96.csv` so BINND's own scripts can read it.

# %%
import random
rng = random.Random(7); baits = dnalab.make_baits(26, seed=7)
preys = ([dnalab.revcomp(b) for b in baits] + [dnalab.mutate(dnalab.revcomp(b), 3, rng) for b in baits]
         + [dnalab.mutate(dnalab.revcomp(b), 6, rng) for b in baits[:22]] + [dnalab.random_seq(rng) for _ in range(22)])
pairs = [(b, p) for b in baits for p in preys]
with open(os.path.join(WORK, "matrix_26x96.csv"), "w") as f:
    f.write("bait,prey\n" + "".join(f"{b},{p}\n" for b, p in pairs))
print(len(baits), "baits x", len(preys), "preys =", len(pairs), "pairs")

# %% [markdown]
# ## 3. Build: run the released model
# Write `binnd_predict(baits, preys)` returning BINND's probability of binding for each pair. The likely route: write the pairs to
# a file, run BINND's inference code inside its own environment (for example `conda run -n BINND python ...`), and read the
# predictions back. Or, since the networks are plain PyTorch, import `BINND` from the clone's `src/networks/cnn.py` and load the
# weights here. Read `inference_demo/sample_inference.py` with Claude first: check its encoding against yours from desk lab 2,
# the input shape the network expects, and what `forward` returns. Do not guess.

# %%
#<ref
sys.path.insert(0, os.path.join(BINND_DIR, "src"))
from networks.cnn import BINND, BINNDLite

def load_binnd(lite=False):
    m = (BINNDLite if lite else BINND)()
    m.load_state_dict(torch.load(os.path.join(BINND_DIR, "inference_demo", "BINNDLite.pt" if lite else "BINND.pt"), map_location="cpu"))
    return m.eval()

binnd = load_binnd(); print(f"BINND loaded: {sum(p.numel() for p in binnd.parameters()):,} parameters")

def binnd_predict(baits, preys, model=binnd, batch=2000):
    X = dnalab.encode_interleaved(baits, preys)   # same layout as sample_inference.encode_sequences: A,C,G,T rows; seq2 reversed
    with torch.no_grad():                         # the network wants (batch, 1, 4, 40) and returns (logits, probabilities)
        return np.concatenate([model(torch.tensor(X[i:i + batch]).unsqueeze(1))[1].squeeze(-1).numpy() for i in range(0, len(X), batch)])
#>
#<start
binnd_predict = None   # Build: binnd_predict(baits, preys) -> numpy array of probabilities from the released BINND model
#>

def standin_predict(baits, preys):
    """STAND-IN, not BINND: your mini-BINND from desk lab 2 if it was saved, otherwise a squashed primer3 free energy."""
    path = os.path.join(WORK, "mini_binnd.pt")
    try:
        m = dnalab.PairCNN(); m.load_state_dict(torch.load(path)); return dnalab.predict(m, dnalab.encode_interleaved(baits, preys))
    except Exception:
        return 1 / (1 + np.exp(dnalab.duplex_dg(baits, preys) + 4.0))

predict = binnd_predict if ready(binnd_predict) else standin_predict
who = "BINND" if predict is binnd_predict else "STAND-IN (not BINND)"
P = predict([b for b, _ in pairs], [p for _, p in pairs]).reshape(26, 96)
plt.figure(figsize=(9, 3)); plt.imshow(P, aspect="auto", cmap="viridis", vmin=0, vmax=1); plt.colorbar(label="P(bound)")
plt.xlabel("prey: 26 partners | 26 with 3 mutations | 22 with 6 | 22 random"); plt.ylabel("bait"); plt.title(who); plt.show()
diag = lambda block: np.mean([P[i, block * 26 + i] for i in range(26 if block < 2 else 22)])
print(f"{who}: mean P on perfect partners {diag(0):.2f}, 3 mutations {diag(1):.2f}, 6 mutations {diag(2):.2f}, "
      f"random preys {P[:, 74:].mean():.2f}, off-target pairs {np.mean([P[i, j] for i in range(26) for j in range(74) if j % 26 != i]):.2f}")

# %% [markdown]
# ## 4. Build: reproduce one evaluation figure on a subset of the public data
# Pick one figure from the paper or the repository (the ROC curve on the test set is the simplest) and reproduce it on a random
# subset of the public test data: say 100,000 pairs on a laptop, more on the cluster. Write `load_public_subset(n)` returning
# (baits, preys, labels). Before you sample, find out how the published split was made, so you do not test on training pairs.
# The demo test file is the obvious start; whether its pairs were in the released model's training data is one of the things to
# find out (and, if you cannot, to list as a caveat). BINND on a CPU takes roughly a minute per 100,000 pairs.

# %%
N_PUBLIC = 20_000
#<ref
import csv
def load_public_subset(n, seed=0):
    rows = list(csv.DictReader(open(os.path.join(BINND_DIR, "data", "demo", "test.csv"))))
    pick = np.random.default_rng(seed).choice(len(rows), min(n, len(rows)), replace=False)
    return (np.array([rows[i]["Seq1"] for i in pick]), np.array([rows[i]["Seq2"] for i in pick]),
            np.array([float(rows[i]["Label"]) for i in pick]))
#>
#<start
load_public_subset = None   # Build: load_public_subset(n) -> (baits, preys, labels) from BINND's public test data
#>

if ready(load_public_subset):
    b, p, yl = load_public_subset(N_PUBLIC); source = f"BINND demo test file, {len(yl):,} pairs"
else:
    D = dnalab.load_or_make_family_dataset(); idx = np.random.default_rng(0).choice(len(D["y"]), 5_000, replace=False)
    b, p, yl = D["bait"][idx], D["prey"][idx], D["y"][idx]; source = "STAND-IN: simulated pairs from desk lab 3"
s = predict(list(b), list(p))
fpr, tpr, _ = roc_curve(yl, s)
plt.figure(figsize=(4, 4)); plt.plot(fpr, tpr, label=f"{who}: AUC {roc_auc_score(yl, s):.3f}"); plt.plot([0, 1], [0, 1], "k:", lw=1)
plt.xlabel("false positive rate"); plt.ylabel("true positive rate"); plt.title(source, fontsize=9); plt.legend(); plt.show()
print(f"{source}: accuracy at 0.5 {np.mean((s >= .5) == (yl >= .5)):.3f}, ROC area {roc_auc_score(yl, s):.3f} "
      f"(model card, full test set: 83 percent, 0.88)")

# %% [markdown]
# ## 5. Discrepancies
# Everything that did not match: the paper against the repository, the README against what actually happened, your numbers
# against the published ones. Each with what you checked. This list is the most useful thing you will take from the lab.

# %%
discrepancies = [
    # "README says X; running it did Y (checked by ...)",
]
with open(os.path.join(WORK, "4.13-findings.md"), "w") as f:
    f.write("# Desk lab 5 findings\n\n" + "".join(f"- {k}: {v or '(not found yet)'}\n" for k, v in found.items())
            + "\n## Discrepancies\n\n" + ("".join(f"- {d}\n" for d in discrepancies) or "- (none recorded yet)\n"))
print(open(os.path.join(WORK, "4.13-findings.md")).read())

# %% [markdown]
# **Say it aloud:** one sentence linking this to DNA. (For example: what would you need to change in BINND's data before trusting
# it to predict binding for 30-mers, or in magnesium?)
