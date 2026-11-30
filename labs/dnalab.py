"""dnalab: the finished pieces from desk labs 1 and 2, gathered into one module so later labs can import them.

Desk lab 2 (4.10) has you build each of these by hand in the notebook. From desk lab 3 on, the notebooks import them from here,
so you can change one thing at a time and compare. Read this file once with Claude before lab 3: nothing in it should surprise you.
"""
import os, random, time
import numpy as np
import torch
from torch import nn

BASES = "ACGT"
COMP = str.maketrans("ACGT", "TGCA")
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_work")          # git-ignored: data, models and results you make at the desk
os.makedirs(WORK, exist_ok=True)


def set_seed(seed):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)


def revcomp(s):
    return s.translate(COMP)[::-1]


def random_seq(rng, n=20):
    return "".join(rng.choice(BASES) for _ in range(n))


def mutate(s, m, rng):
    """Change m distinct positions of s to a different base."""
    s = list(s)
    for i in rng.sample(range(len(s)), m):
        s[i] = rng.choice([b for b in BASES if b != s[i]])
    return "".join(s)


def make_pairs(n, seed=0, length=20):
    """n (bait, prey) pairs. Each prey is the bait's reverse complement with m random mutations, m drawn evenly from 0 to length,
    so the set runs from perfect partners to unrelated strands. Purely random pairs almost never bind, which would make a dull set."""
    rng = random.Random(seed)
    baits, preys, ms = [], [], []
    for _ in range(n):
        b = random_seq(rng, length); m = rng.randint(0, length)
        baits.append(b); preys.append(mutate(revcomp(b), m, rng)); ms.append(m)
    return baits, preys, np.array(ms)


def duplex_dg(baits, preys, mv=50.0, dv=0.0, dna=50.0, temp=37.0):
    """Heterodimer free energy in kcal/mol from primer3's nearest-neighbour DNA model (more negative = tighter).
    mv/dv: monovalent/divalent salt in mM; dna: strand concentration in nM; temp in degrees C."""
    import primer3
    return np.array([primer3.calc_heterodimer(b, p, mv_conc=mv, dv_conc=dv, dna_conc=dna, temp_c=temp).dg / 1000.0
                     for b, p in zip(baits, preys)], dtype=np.float32)


def label_balanced(dg, noise_sd=0.0, seed=0):
    """Bound (1) if the (optionally noisy) free energy is below the median, so the classes are balanced.
    noise_sd (kcal/mol) stands in for assay noise; without it the free-energy baseline is a perfect oracle."""
    rng = np.random.default_rng(seed)
    noisy = dg + rng.normal(0, noise_sd, size=len(dg)) if noise_sd else dg
    thr = float(np.median(noisy))
    return (noisy < thr).astype(np.float32), thr


def onehot(seqs):
    idx = np.array([[BASES.index(c) for c in s] for s in seqs])
    out = np.zeros((len(seqs), 4, idx.shape[1]), dtype=np.float32)
    np.put_along_axis(out, idx[:, None, :], 1.0, axis=1)
    return out


def encode_interleaved(baits, preys):
    """BINND-style 4 x 40 input: bait position 1, prey position 20, bait position 2, prey position 19, ...
    so each pair of columns is a would-be base pair when the strands lie antiparallel."""
    b, p = onehot(baits), onehot(preys)[:, :, ::-1]
    out = np.empty((len(baits), 4, b.shape[2] * 2), dtype=np.float32)
    out[:, :, 0::2], out[:, :, 1::2] = b, p
    return out


def encode_concat(baits, preys):
    """The naive 4 x 40 input: the whole bait, then the whole prey, each written 5' to 3'."""
    return np.concatenate([onehot(baits), onehot(preys)], axis=2)


def matches(baits, preys):
    """Hamming-style baseline score: how many of the 20 antiparallel positions are Watson-Crick partners (higher = more likely bound)."""
    return np.array([sum(x == y for x, y in zip(revcomp(b), p)) for b, p in zip(baits, preys)], dtype=np.float32)


def split_random(n, seed=0, frac=(0.8, 0.1, 0.1)):
    idx = np.random.default_rng(seed).permutation(n)
    a, b = int(frac[0] * n), int((frac[0] + frac[1]) * n)
    return idx[:a], idx[a:b], idx[b:]


class PairCNN(nn.Module):
    """A small BINND-shaped network: convolution blocks, then fully connected layers, one logit out."""
    def __init__(self, filters=64, width=128, dropout=0.2, n_conv=3, kernel=5, length=40):
        super().__init__()
        layers, c = [], 4
        for _ in range(n_conv):
            layers += [nn.Conv1d(c, filters, kernel, padding=kernel // 2), nn.BatchNorm1d(filters), nn.ReLU()]
            c = filters
        layers += [nn.MaxPool1d(2)]
        self.conv = nn.Sequential(*layers)
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(filters * (length // 2), width), nn.ReLU(), nn.Dropout(dropout),
                                  nn.Linear(width, width // 2), nn.ReLU(), nn.Dropout(dropout), nn.Linear(width // 2, 1))

    def forward(self, x):
        return self.head(self.conv(x)).squeeze(-1)


def count_params(model):
    return sum(p.numel() for p in model.parameters())


def predict(model, X, batch=4096):
    """Probabilities, always in evaluation mode (dropout off, batch-norm using its running averages)."""
    model.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(X), batch):
            out.append(torch.sigmoid(model(torch.as_tensor(X[i:i + batch]))).numpy())
    return np.concatenate(out)


def accuracy(p, y, thr=0.5):
    return float(((p >= thr) == (y >= 0.5)).mean())


def train(model, Xtr, ytr, Xva, yva, epochs=5, lr=1e-3, batch=512, patience=2, weight_decay=0.0, log=print, on_epoch=None):
    """Adam + binary cross-entropy with early stopping on validation loss. Returns the history and restores the best weights."""
    opt = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    lossf = nn.BCEWithLogitsLoss()
    Xtr_t, ytr_t = torch.as_tensor(Xtr), torch.as_tensor(ytr)
    Xva_t, yva_t = torch.as_tensor(Xva), torch.as_tensor(yva)
    hist, best, best_state, bad = [], float("inf"), None, 0
    for ep in range(epochs):
        t0 = time.time(); model.train(); perm = torch.randperm(len(Xtr_t)); tot = 0.0
        for i in range(0, len(perm), batch):
            j = perm[i:i + batch]
            opt.zero_grad(); loss = lossf(model(Xtr_t[j]), ytr_t[j]); loss.backward(); opt.step()
            tot += loss.item() * len(j)
        model.eval()
        with torch.no_grad():
            va = lossf(model(Xva_t), yva_t).item()
            vacc = float(((model(Xva_t) > 0).float() == yva_t).float().mean())
        hist.append({"epoch": ep + 1, "train_loss": tot / len(perm), "val_loss": va, "val_acc": vacc, "secs": time.time() - t0})
        if log: log(f"epoch {ep + 1}: train loss {tot / len(perm):.4f}  val loss {va:.4f}  val acc {vacc:.3f}  ({time.time() - t0:.0f} s)")
        if on_epoch: on_epoch(ep, va)          # e.g. report to Optuna, which may raise to prune the trial
        if va < best - 1e-4:
            best, bad = va, 0; best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                if log: log(f"early stop: no improvement for {patience} epochs")
                break
    if best_state: model.load_state_dict(best_state)
    return hist


def load_or_make_dataset(n=200_000, seed=0, noise_sd=0.5):
    """The desk-lab-2 dataset, cached in labs/_work so every later lab uses the same pairs."""
    path = os.path.join(WORK, f"pairs_{n}_{seed}_{noise_sd}.npz")
    if os.path.exists(path):
        z = np.load(path, allow_pickle=False)
        return {k: z[k] for k in z.files}
    baits, preys, ms = make_pairs(n, seed)
    dg = duplex_dg(baits, preys)
    y, thr = label_balanced(dg, noise_sd, seed)
    d = {"bait": np.array(baits), "prey": np.array(preys), "m": ms, "dg": dg, "y": y, "thr": np.array(thr)}
    np.savez(path, **d)
    return d


def make_baits(n, seed=0, length=20, min_hamming=10):
    """n random baits with pairwise Hamming distance at least min_hamming, as BINND's 26 baits were chosen."""
    rng, out = random.Random(seed), []
    while len(out) < n:
        b = random_seq(rng, length)
        if all(sum(x != y for x, y in zip(b, o)) >= min_hamming for o in out): out.append(b)
    return out


def load_or_make_family_dataset(n_baits=40, per_bait=2500, seed=1, noise_sd=0.5):
    """A BINND-shaped set: a few baits, each tested against many preys (its reverse complement with 0 to 20 mutations).
    Same labelling as desk lab 2. Cached in labs/_work."""
    path = os.path.join(WORK, f"families_{n_baits}x{per_bait}_{seed}_{noise_sd}.npz")
    if os.path.exists(path):
        z = np.load(path, allow_pickle=False)
        return {k: z[k] for k in z.files}
    rng = random.Random(seed); baits_u = make_baits(n_baits, seed)
    bait, prey, fam, ms = [], [], [], []
    for f, b in enumerate(baits_u):
        for _ in range(per_bait):
            m = rng.randint(0, len(b)); bait.append(b); prey.append(mutate(revcomp(b), m, rng)); fam.append(f); ms.append(m)
    dg = duplex_dg(bait, prey)
    y, thr = label_balanced(dg, noise_sd, seed)
    d = {"bait": np.array(bait), "prey": np.array(prey), "family": np.array(fam), "m": np.array(ms), "dg": dg, "y": y, "thr": np.array(thr)}
    np.savez(path, **d)
    return d


def kmer_matrix(seqs, k=3):
    """Presence/absence of each of the 4**k k-mers, one row per sequence (for fast Jaccard)."""
    idx = {"".join(t): i for i, t in enumerate(__import__("itertools").product(BASES, repeat=k))}
    M = np.zeros((len(seqs), len(idx)), dtype=np.float32)
    for r, s in enumerate(seqs):
        for i in range(len(s) - k + 1): M[r, idx[s[i:i + k]]] = 1.0
    return M


def kmer_set(s, k=3):
    return {s[i:i + k] for i in range(len(s) - k + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b)
