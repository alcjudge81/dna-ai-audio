# %% [markdown]
# # Desk lab 1 (4.9): a first training loop (starter)
#
# **Goal.** Train a tiny two-layer network in PyTorch on made-up two-class data, watch the loss fall, overfit one batch of 16 on
# purpose, then break training three ways (learning rate too high, labels shuffled, evaluation in training mode) and write one
# line on what each failure looked like. About 75 minutes.
#
# **How to work.** Open Claude Code in the `labs` folder and paste `4.9/PROMPT.md`. Cells marked **Build** are yours to write with
# Claude; until you do, the cells after them print a reminder instead of failing. Every other cell already works.
# `reference.ipynb` is a worked version: open it only to compare, after you have your own.

# %%
import numpy as np, torch, matplotlib.pyplot as plt
from torch import nn
from sklearn.datasets import make_moons
torch.manual_seed(0); np.random.seed(0)

def ready(*things):
    """True once every Build step this cell depends on exists; otherwise says what to build first."""
    if any(t is None for t in things):
        print("Not built yet: finish the Build cells above, then re-run this one."); return False
    return True

notes = {}   # one line per experiment, saved at the end

# %% [markdown]
# ## 1. The data
# Two interleaved half-moons in a plane, with noise, so no straight line separates them. 2,000 points: 1,600 to train on, 400 held
# out to validate. Nothing about DNA yet: the point is to see training behave, and misbehave, on something you can picture.

# %%
X, y = make_moons(n_samples=2000, noise=0.25, random_state=0)
X = torch.tensor(X, dtype=torch.float32); y = torch.tensor(y, dtype=torch.float32)
Xtr, ytr, Xva, yva = X[:1600], y[:1600], X[1600:], y[1600:]
print("train", tuple(Xtr.shape), "validation", tuple(Xva.shape), "fraction of class 1:", float(y.mean()))
plt.figure(figsize=(4, 3)); plt.scatter(Xtr[:, 0], Xtr[:, 1], c=ytr, s=4, cmap="coolwarm"); plt.title("training data"); plt.show()

# %% [markdown]
# ## 2. Build: the network
# Two layers: a hidden layer of 64 units, then one output number (a logit: positive means class 1). Put batch normalisation, a
# ReLU and dropout (p = 0.3) between them. Batch norm and dropout behave differently in training and evaluation mode, which is
# what makes failure three visible. Ask Claude to explain what each line does before you run it.

# %%
#<ref
class TwoLayer(nn.Module):
    def __init__(self, hidden=64, p=0.3):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2, hidden), nn.BatchNorm1d(hidden), nn.ReLU(), nn.Dropout(p), nn.Linear(hidden, 1))
    def forward(self, x):
        return self.net(x).squeeze(-1)
#>
#<start
TwoLayer = None   # Build: a class TwoLayer(nn.Module) as described above; forward returns one logit per row
#>
if ready(TwoLayer):
    m = TwoLayer(); out = m(Xtr[:5])
    assert out.shape == (5,), f"expected 5 logits, got {tuple(out.shape)}"
    print("shape check passed;", sum(p.numel() for p in m.parameters()), "parameters")

# %% [markdown]
# ## 3. Build: the training loop and an evaluation function
# `fit(model, X, y, lr, epochs, batch)` runs Adam on binary cross-entropy with logits, shuffling each epoch, and returns the loss
# of every step. `evaluate(model, X, y, train_mode=False)` returns accuracy; it must switch the model to evaluation mode unless
# `train_mode=True` (that switch exists so you can break it on purpose in step 6).

# %%
#<ref
def fit(model, X, y, lr=1e-2, epochs=30, batch=64):
    opt = torch.optim.Adam(model.parameters(), lr=lr); lossf = nn.BCEWithLogitsLoss(); losses = []
    for _ in range(epochs):
        model.train(); perm = torch.randperm(len(X))
        for i in range(0, len(X), batch):
            j = perm[i:i + batch]
            if len(j) < 2: continue          # batch norm needs at least two rows
            opt.zero_grad(); loss = lossf(model(X[j]), y[j]); loss.backward(); opt.step(); losses.append(loss.item())
    return losses

def evaluate(model, X, y, train_mode=False):
    model.train(train_mode)
    with torch.no_grad():
        return float(((model(X) > 0).float() == y).float().mean())
#>
#<start
fit = None        # Build: fit(model, X, y, lr=1e-2, epochs=30, batch=64) -> list of per-step losses
evaluate = None   # Build: evaluate(model, X, y, train_mode=False) -> accuracy between 0 and 1
#>

# %% [markdown]
# ## 4. Train and plot the loss
# Expect the loss to fall fast, then flatten; validation accuracy should land well above 0.9.

# %%
def plot_losses(curves, title):
    plt.figure(figsize=(5, 3))
    for label, ls in curves.items(): plt.plot(ls, label=label, lw=1)
    plt.xlabel("step"); plt.ylabel("training loss"); plt.yscale("log"); plt.title(title); plt.legend(); plt.show()

if ready(TwoLayer, fit, evaluate):
    torch.manual_seed(0); model = TwoLayer(); losses = fit(model, Xtr, ytr)
    print(f"final loss {np.mean(losses[-20:]):.3f}; train accuracy {evaluate(model, Xtr, ytr):.3f}; validation accuracy {evaluate(model, Xva, yva):.3f}")
    plot_losses({"lr 0.01": losses}, "a healthy run")

# %% [markdown]
# ## 5. Overfit one batch of 16, on purpose
# If a network cannot drive the loss on 16 examples towards zero, something in the plumbing is broken, and no amount of data will
# fix it. This is the cheapest test in deep learning: run it first on every new model.

# %%
if ready(TwoLayer, fit, evaluate):
    torch.manual_seed(0); tiny = TwoLayer(p=0.0); xb, yb = Xtr[:16], ytr[:16]
    l16 = fit(tiny, xb, yb, lr=1e-2, epochs=300, batch=16)
    print(f"loss on the batch of 16: start {l16[0]:.3f}, end {l16[-1]:.4f}; accuracy on it {evaluate(tiny, xb, yb):.2f}")
    plot_losses({"16 examples": l16}, "overfitting one batch")

# %% [markdown]
# ## 6. Break it three ways
# Run each, look at the curve and the numbers, and predict what you will see before you run it.

# %%
if ready(TwoLayer, fit, evaluate):
    torch.manual_seed(0); hot = TwoLayer(); l_hot = fit(hot, Xtr, ytr, lr=3.0)
    print(f"(a) learning rate 3.0: final loss {np.mean(l_hot[-20:]):.3f}; validation accuracy {evaluate(hot, Xva, yva):.3f}")

    torch.manual_seed(0); shuf = TwoLayer(); y_shuf = ytr[torch.randperm(len(ytr))]
    l_shuf = fit(shuf, Xtr, y_shuf, epochs=60)
    print(f"(b) shuffled labels: accuracy on the shuffled training labels {evaluate(shuf, Xtr, y_shuf):.3f}; validation {evaluate(shuf, Xva, yva):.3f}")
    plot_losses({"healthy": losses, "lr 3.0": l_hot, "shuffled labels": l_shuf}, "three runs")

    eval_runs = [evaluate(model, Xva[:64], yva[:64]) for _ in range(5)]
    train_runs = [evaluate(model, Xva[:64], yva[:64], train_mode=True) for _ in range(5)]
    print("(c) same model, same 64 validation points, five times each")
    print("    evaluation mode:", [round(a, 3) for a in eval_runs])
    print("    training mode:  ", [round(a, 3) for a in train_runs])

# %% [markdown]
# ## 7. One line each
# Write what each failure looked like, in your own words, as you would want to recognise it in a real run months from now.

# %%
notes["healthy"] = ""          # e.g. what the curve did and where accuracy ended
notes["overfit 16"] = ""
notes["lr too high"] = ""
notes["labels shuffled"] = ""
notes["eval in training mode"] = ""
import os; os.makedirs("../_work", exist_ok=True)
with open("../_work/4.9-notes.md", "w") as f:
    f.write("# Desk lab 1 notes\n\n" + "\n".join(f"- {k}: {v or '(not written yet)'}" for k, v in notes.items()) + "\n")
print(open("../_work/4.9-notes.md").read())

# %% [markdown]
# **Say it aloud:** one sentence linking this to DNA. (For example: which of these failures could hide in a binding model that
# looks 83 percent accurate?)
