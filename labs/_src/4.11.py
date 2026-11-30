# %% [markdown]
# # Desk lab 3 (4.11): evaluate like a reviewer (starter)
#
# **Goal.** Ask of your own model the questions lesson 4.2 asked of BINND. Re-split so the test strands are unlike the training
# ones; measure how similar they really are by k-mer Jaccard overlap; read the confusion matrix at several thresholds; check
# calibration; and test whether the interleaved encoding really helps, over five seeds. About two hours.
#
# **How to work.** Open Claude Code in the `labs` folder and paste `4.11/PROMPT.md`. From this lab on, the pieces you built in desk
# lab 2 come from `dnalab.py`. Cells marked **Build** are yours; until then, later cells print a reminder.

# %%
import time, numpy as np, torch, matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score
import sys; sys.path.insert(0, "..")
import dnalab
dnalab.set_seed(0)
EPOCHS, N_SEEDS = 4, 5

def ready(*things):
    if any(t is None for t in things):
        print("Not built yet: finish the Build cells above, then re-run this one."); return False
    return True

# %% [markdown]
# ## 1. A BINND-shaped dataset
# Desk lab 2 gave every pair its own random bait, so no strand ever came back. BINND was different: 26 baits, each tested
# against a large prey library. This set copies that shape: 40 baits, chosen so every two differ in at least 10 of 20 positions,
# each against 2,500 preys (its reverse complement with 0 to 20 mutations). 100,000 pairs, labelled exactly as in lab 2.

# %%
D = dnalab.load_or_make_family_dataset(n_baits=40, per_bait=2500)
bait, prey, fam, y = D["bait"], D["prey"], D["family"], D["y"]
X_int = dnalab.encode_interleaved(bait, prey); X_cat = dnalab.encode_concat(bait, prey)
print(f"{len(y):,} pairs, {len(set(bait))} baits, {len(set(prey)):,} distinct preys, fraction bound {y.mean():.2f}")

# %% [markdown]
# ## 2. Build: a split that holds out whole baits
# The random split (`dnalab.split_random`) puts every bait in training and test alike. Write `split_by_bait(fam, seed)` that
# returns train, validation and test indices such that whole baits go to one side only: about 70 percent of baits to train,
# 10 to validation, 20 to test. It is the "hold out sequence families" option from the brief; clustering strands by k-mer
# profile is the other, and worth trying if time allows.

# %%
#<ref
def split_by_bait(fam, seed=0):
    fams = np.random.default_rng(seed).permutation(np.unique(fam)); n = len(fams)
    tr_f, va_f, te_f = fams[:int(.7 * n)], fams[int(.7 * n):int(.8 * n)], fams[int(.8 * n):]
    return tuple(np.where(np.isin(fam, f))[0] for f in (tr_f, va_f, te_f))
#>
#<start
split_by_bait = None   # Build: split_by_bait(fam, seed) -> (train_idx, val_idx, test_idx), no bait on two sides
#>
splits = {"random": dnalab.split_random(len(y), seed=0)}
if ready(split_by_bait):
    splits["held-out baits"] = split_by_bait(fam, 0)
    tr, va, te = splits["held-out baits"]
    assert not set(fam[tr]) & set(fam[te]) and not set(fam[va]) & set(fam[te]), "a bait appears on both sides"
    print("no bait is shared between train and test")
for k, (tr, va, te) in splits.items(): print(f"{k}: {len(tr):,} train / {len(va):,} validation / {len(te):,} test")

# %% [markdown]
# ## 3. Build: how similar are test strands to training strands?
# For a sample of test sequences, find the largest 3-mer Jaccard similarity to any training sequence (the share of 3-mers two
# strands have in common, out of all 3-mers either has). Write `nn_jaccard(test_seqs, train_seqs)`. `dnalab.kmer_matrix` gives
# 0/1 rows of 64 columns; intersection and union counts are then matrix products, so no Python loop over pairs is needed.

# %%
#<ref
def nn_jaccard(test_seqs, train_seqs, k=3):
    A, B = dnalab.kmer_matrix(test_seqs, k), dnalab.kmer_matrix(train_seqs, k)
    inter = A @ B.T; union = A.sum(1)[:, None] + B.sum(1)[None, :] - inter
    return (inter / union).max(1)
#>
#<start
nn_jaccard = None   # Build: nn_jaccard(test_seqs, train_seqs, k=3) -> for each test sequence, its highest Jaccard to any training sequence
#>
if ready(nn_jaccard):
    rng = np.random.default_rng(0); plt.figure(figsize=(5, 3))
    for k, (tr, va, te) in splits.items():
        s = nn_jaccard(prey[rng.choice(te, 300, replace=False)], np.unique(prey[tr]))
        b = nn_jaccard(np.unique(bait[te]), np.unique(bait[tr]))
        print(f"{k}: test preys, median nearest-neighbour Jaccard {np.median(s):.2f}; test baits {np.median(b):.2f}")
        plt.hist(s, 30, alpha=.6, label=f"{k} (preys)")
    plt.xlabel("highest 3-mer Jaccard to any training prey"); plt.legend(); plt.show()

# %% [markdown]
# ## 4. Train one model per split, and compare
# The same network and settings on both splits. Lesson 4.2 described BINND's generalisation gap: about 0.55 when trained on few
# baits, about 0.8 with eleven. Predict your own gap first. Here the labels come from a physical model that treats every bait the
# same way, so the gap may be much smaller than with measured labels; ask Claude why, and what that says about simulated data.

# %%
models, probs = {}, {}
for k, (tr, va, te) in splits.items():
    dnalab.set_seed(0); m = dnalab.PairCNN()
    dnalab.train(m, X_int[tr], y[tr], X_int[va], y[va], epochs=EPOCHS, log=None)
    p = dnalab.predict(m, X_int[te]); models[k], probs[k] = m, p
    print(f"{k}: test accuracy {dnalab.accuracy(p, y[te]):.3f}, ROC area {roc_auc_score(y[te], p):.3f}")

# %% [markdown]
# ## 5. Build: the confusion matrix across thresholds
# At 0.5 BINND was conservative: few false positives, about 73 percent of true binders found. Write `confusion_table(p, y,
# thresholds)` that prints, for each threshold, true and false positives and negatives, precision and recall. Use the
# held-out-bait model if you built that split.

# %%
#<ref
def confusion_table(p, y, thresholds=(0.1, 0.3, 0.5, 0.7, 0.9)):
    print("threshold    TP     FP     TN     FN   precision recall")
    for t in thresholds:
        pred, pos = p >= t, y >= .5
        tp, fp, tn, fn = (pred & pos).sum(), (pred & ~pos).sum(), (~pred & ~pos).sum(), (~pred & pos).sum()
        print(f"{t:9.1f} {tp:6d} {fp:6d} {tn:6d} {fn:6d} {tp / max(tp + fp, 1):9.3f} {tp / max(tp + fn, 1):6.3f}")
#>
#<start
confusion_table = None   # Build: confusion_table(p, y, thresholds=(0.1, 0.3, 0.5, 0.7, 0.9)) prints one row per threshold
#>
key = "held-out baits" if "held-out baits" in probs else "random"
if ready(confusion_table): confusion_table(probs[key], y[splits[key][2]])

# %% [markdown]
# ## 6. Build: calibration
# When the model says 0.8, is the pair bound 80 percent of the time? Bin the predictions into ten equal-width bins; for each bin
# plot the mean prediction against the fraction actually bound, and compute the expected calibration error (the bin-size-weighted
# mean gap). Write `calibration(p, y, bins=10)` returning (mean prediction per bin, fraction bound per bin, error).

# %%
#<ref
def calibration(p, y, bins=10):
    b = np.minimum((p * bins).astype(int), bins - 1); mp, fb, err = [], [], 0.0
    for i in range(bins):
        s = b == i
        if s.any(): mp.append(p[s].mean()); fb.append(y[s].mean()); err += s.mean() * abs(p[s].mean() - y[s].mean())
    return np.array(mp), np.array(fb), err
#>
#<start
calibration = None   # Build: calibration(p, y, bins=10) -> (mean prediction per bin, fraction bound per bin, expected calibration error)
#>
if ready(calibration):
    plt.figure(figsize=(4, 4)); plt.plot([0, 1], [0, 1], "k:", lw=1)
    for k, p in probs.items():
        mp, fb, err = calibration(p, y[splits[k][2]]); plt.plot(mp, fb, "o-", label=f"{k}  error {err:.3f}")
    plt.xlabel("mean predicted probability"); plt.ylabel("fraction actually bound"); plt.legend(fontsize=8); plt.show()

# %% [markdown]
# ## 7. Does interleaving really help? Five seeds each
# One run per setting proves nothing; seeds alone move results. Train the same network on the interleaved and the concatenated
# encodings, five seeds each, on the hardest split you have, and compare paired by seed. This takes a few minutes.

# %%
tr, va, te = splits[key]; res = {"interleaved": [], "concatenated": []}; t0 = time.time()
for seed in range(N_SEEDS):
    for name, X in (("interleaved", X_int), ("concatenated", X_cat)):
        dnalab.set_seed(seed); m = dnalab.PairCNN()
        dnalab.train(m, X[tr], y[tr], X[va], y[va], epochs=EPOCHS, log=None)
        res[name].append(roc_auc_score(y[te], dnalab.predict(m, X[te])))
diff = np.array(res["interleaved"]) - np.array(res["concatenated"])
for name, v in res.items(): print(f"{name}: ROC area {np.mean(v):.3f} +/- {np.std(v, ddof=1):.3f} over {N_SEEDS} seeds")
print(f"paired difference (interleaved minus concatenated): {diff.mean():+.3f} +/- {diff.std(ddof=1):.3f}; "
      f"interleaved better in {(diff > 0).sum()} of {N_SEEDS} seeds  ({time.time() - t0:.0f} s, split: {key})")

# %% [markdown]
# **Say it aloud:** one sentence linking this to DNA. (For example: which split would you insist on before trusting a binding model
# to design a new set of baits, and why?)
