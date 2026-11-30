# %% [markdown]
# # Desk lab 2 (4.10): a mini-BINND on simulated labels (starter)
#
# **Goal.** Make 200,000 pairs of 20-base strands, label each bound or unbound from a duplex free-energy calculation, encode the
# pairs the way BINND does (interleaved, 4 by 40), train a small 1-D convolutional network, and compare it by ROC curve with two
# baselines: a Hamming-distance count and the raw free energy. About two hours.
#
# **How to work.** Open Claude Code in the `labs` folder and paste `4.10/PROMPT.md`. Cells marked **Build** are yours to write with
# Claude; until then, later cells print a reminder. `reference.ipynb` is a worked version, for comparing afterwards.
# Runs on a laptop CPU: labelling takes under a minute, training a minute or two.

# %%
import os, time, numpy as np, torch, matplotlib.pyplot as plt
from torch import nn
from sklearn.metrics import roc_auc_score, roc_curve
import sys; sys.path.insert(0, "..")
import dnalab                        # only the plumbing is used here: pair generation, one-hot, the baseline count, the split
dnalab.set_seed(0)
N, NOISE_SD = 200_000, 0.5           # pairs; label noise in kcal/mol (see step 2)

def ready(*things):
    if any(t is None for t in things):
        print("Not built yet: finish the Build cells above, then re-run this one."); return False
    return True

# %% [markdown]
# ## 1. The pairs
# Each pair is a random 20-base *bait* and a *prey* made by taking the bait's reverse complement and mutating m positions, with m
# drawn evenly from 0 to 20. So the set runs from perfect partners to unrelated strands. (Purely random pairs almost never bind,
# which would give a dull, lopsided set.) Look at a few and say which you expect to bind.

# %%
baits, preys, m = dnalab.make_pairs(N, seed=0)
for i in range(4): print(baits[i], preys[i], "mutations:", m[i])

# %% [markdown]
# ## 2. Build: labels from a free-energy calculation
# For each pair, compute the heterodimer free energy with `primer3.calc_heterodimer` (nearest-neighbour DNA parameters; use 50 mM
# monovalent salt, no magnesium, 50 nM strands, 37 degrees C; the result's `.dg` is in calories per mole, so divide by 1,000 for
# kcal/mol). Then add Gaussian noise with standard deviation `NOISE_SD` (a stand-in for assay noise) and call a pair bound if its
# noisy free energy is below the median, which makes the classes balanced. Keep the clean free energies in `dg`: they are one of
# the baselines. Ask Claude why, without the noise, that baseline would be a perfect oracle.

# %%
#<ref
import primer3
t0 = time.time()
dg = np.array([primer3.calc_heterodimer(b, p, mv_conc=50, dv_conc=0, dna_conc=50, temp_c=37).dg / 1000 for b, p in zip(baits, preys)],
              dtype=np.float32)
noisy = dg + np.random.default_rng(0).normal(0, NOISE_SD, N)
threshold = float(np.median(noisy)); y = (noisy < threshold).astype(np.float32)
print(f"labelled {N:,} pairs in {time.time() - t0:.0f} s; threshold {threshold:.2f} kcal/mol; fraction bound {y.mean():.2f}")
#>
#<start
dg, y = None, None   # Build: dg (clean free energies, kcal/mol, float32 array of length N) and y (0/1 labels, balanced)
#>
if ready(dg, y):
    plt.figure(figsize=(5, 3)); plt.hist(dg[y == 1], 80, alpha=.6, label="bound"); plt.hist(dg[y == 0], 80, alpha=.6, label="unbound")
    plt.xlabel("duplex free energy (kcal/mol)"); plt.legend(); plt.show()

# %% [markdown]
# ## 3. Build: the interleaved encoding
# `encode(baits, preys)` returns a float32 array of shape (N, 4, 40): four rows for A, C, G, T; columns alternate bait position 1,
# prey position 20, bait position 2, prey position 19, and so on, so each neighbouring pair of columns is a would-be base pair when
# the strands lie antiparallel. `dnalab.onehot(seqs)` gives (N, 4, 20) to start from. The check below compares yours with a
# hand-worked example.

# %%
#<ref
def encode(baits, preys):
    b, p = dnalab.onehot(baits), dnalab.onehot(preys)[:, :, ::-1]
    out = np.empty((len(baits), 4, 40), dtype=np.float32)
    out[:, :, 0::2], out[:, :, 1::2] = b, p
    return out
#>
#<start
encode = None   # Build: encode(baits, preys) -> (N, 4, 40) float32, interleaved as described
#>
if ready(encode):
    t = encode(["AC" + "A" * 18], ["G" * 19 + "T"])            # prey written 5'->3'; its last base sits next to the bait's first
    cols = "".join("ACGT"[t[0, :, j].argmax()] for j in range(6))
    assert t.shape == (1, 4, 40) and cols == "ATCGAG", f"first six columns read {cols}, expected ATCGAG"
    X = encode(baits, preys); print("encoding check passed:", X.shape)
else:
    X = None

# %% [markdown]
# ## 4. Build: a small convolutional network and its training loop
# Shape it like BINND, smaller: three 1-D convolution layers (64 filters, width 5, each followed by batch norm and ReLU), a max
# pool, then fully connected layers 128 and 64 wide with dropout, ending in one logit. Train with Adam (learning rate 0.001),
# binary cross-entropy with logits, batch 512, for up to 5 epochs with early stopping on validation loss (patience 2). Split
# 8:1:1 at random. Before the full run, have Claude overfit one batch of 64 as in desk lab 1.

# %%
if X is not None:
    tr, va, te = dnalab.split_random(N, seed=0)
    Xtr, Xva, Xte = (torch.tensor(X[i]) for i in (tr, va, te)); ytr, yva, yte = (torch.tensor(y[i]) for i in (tr, va, te))
#<ref
class MiniBINND(nn.Module):
    def __init__(self, filters=64, width=128, p=0.2):
        super().__init__()
        conv = []
        for c_in in (4, filters, filters):
            conv += [nn.Conv1d(c_in, filters, 5, padding=2), nn.BatchNorm1d(filters), nn.ReLU()]
        self.conv = nn.Sequential(*conv, nn.MaxPool1d(2))
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(filters * 20, width), nn.ReLU(), nn.Dropout(p),
                                  nn.Linear(width, width // 2), nn.ReLU(), nn.Dropout(p), nn.Linear(width // 2, 1))
    def forward(self, x):
        return self.head(self.conv(x)).squeeze(-1)

def train(model, epochs=5, lr=1e-3, batch=512, patience=2):
    opt = torch.optim.Adam(model.parameters(), lr=lr); lossf = nn.BCEWithLogitsLoss(); best, bad, state, hist = 9e9, 0, None, []
    for ep in range(epochs):
        model.train(); perm = torch.randperm(len(Xtr))
        for i in range(0, len(perm), batch):
            j = perm[i:i + batch]; opt.zero_grad(); lossf(model(Xtr[j]), ytr[j]).backward(); opt.step()
        model.eval()
        with torch.no_grad(): v = lossf(model(Xva), yva).item()
        hist.append(v); print(f"epoch {ep + 1}: validation loss {v:.4f}")
        if v < best - 1e-4: best, bad, state = v, 0, {k: t.clone() for k, t in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience: print("early stop"); break
    model.load_state_dict(state); return hist
#>
#<start
MiniBINND, train = None, None   # Build: the network class, and train(model) using Xtr/ytr and Xva/yva defined above
#>

# %%
if ready(X, MiniBINND, train):
    torch.manual_seed(0); model = MiniBINND()
    print(f"{sum(p.numel() for p in model.parameters()):,} parameters (BINND itself has 4,467,969)")
    t0 = time.time(); train(model); print(f"trained in {time.time() - t0:.0f} s")
    model.eval()
    with torch.no_grad(): p_cnn = torch.sigmoid(model(Xte)).numpy()
    print(f"test accuracy at threshold 0.5: {((p_cnn > .5) == (yte.numpy() > .5)).mean():.3f}")
    os.makedirs("../_work", exist_ok=True); torch.save(model.state_dict(), "../_work/mini_binnd.pt")

# %% [markdown]
# ## 5. Compare with the baselines by ROC curve
# Two baselines, no learning involved. **Hamming:** count how many of the 20 antiparallel positions are Watson-Crick partners
# (20 minus the Hamming distance to the bait's reverse complement). **Free energy:** the clean free energy itself, more negative
# meaning more likely bound. The free energy made the labels, so it is close to a ceiling here; the gap between it and the
# network is what the network has not yet learned of the physics.

# %%
if ready(X, MiniBINND, train, dg):
    yt = y[te]; scores = {"mini-BINND": p_cnn, "Hamming count": dnalab.matches(np.array(baits)[te], np.array(preys)[te]),
                          "free energy (labeller)": -dg[te]}
    plt.figure(figsize=(4.5, 4))
    for name, s in scores.items():
        fpr, tpr, _ = roc_curve(yt, s); plt.plot(fpr, tpr, label=f"{name}  AUC {roc_auc_score(yt, s):.3f}")
    plt.plot([0, 1], [0, 1], "k:", lw=1); plt.xlabel("false positive rate"); plt.ylabel("true positive rate"); plt.legend(fontsize=8)
    plt.title("held-out pairs"); plt.show()

# %% [markdown]
# ## 6. Check your pieces against the module
# Later labs import `dnalab.py`, which holds finished versions of what you just built. If these agree, you can trust it.

# %%
if ready(encode):
    a = encode(baits[:500], preys[:500]); assert np.array_equal(a, dnalab.encode_interleaved(baits[:500], preys[:500]))
    print("your encode matches dnalab.encode_interleaved")
if ready(dg):
    assert np.allclose(dg[:200], dnalab.duplex_dg(baits[:200], preys[:200]), atol=1e-3); print("your free energies match dnalab.duplex_dg")

# %% [markdown]
# **Say it aloud:** one sentence linking this to DNA. (For example: BINND's network trained on simulated free energies scored 66
# percent on measured binding. What does your near-perfect free-energy baseline here say about where its labels came from?)
