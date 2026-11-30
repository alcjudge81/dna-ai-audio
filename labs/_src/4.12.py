# %% [markdown]
# # Desk lab 4 (4.12): tune and shrink (starter)
#
# **Goal.** Search learning rate, dropout, number of filters and layer width automatically with Optuna, stopping poor trials
# early; then build a model a quarter of the size and plot accuracy against parameter count and against CPU inference time.
# BINND did the same with Ray Tune and ASHA, and released BINND-Lite: 1,092,225 parameters against 4,467,969. About 90 minutes.
#
# **How to work.** Open Claude Code in the `labs` folder and paste `4.12/PROMPT.md`. Cells marked **Build** are yours.

# %%
import time, numpy as np, torch, optuna, matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score
import sys; sys.path.insert(0, "..")
import dnalab
dnalab.set_seed(0); optuna.logging.set_verbosity(optuna.logging.WARNING)
N_TRIALS, MAX_EPOCHS, N_TRAIN = 16, 4, 30_000      # raise these at the desk if you have time; this runs in about five minutes

def ready(*things):
    if any(t is None for t in things):
        print("Not built yet: finish the Build cells above, then re-run this one."); return False
    return True

# %% [markdown]
# ## 1. Data and split
# The BINND-shaped set from desk lab 3, split by bait so the score means something. The search sees only training and validation
# pairs; the test pairs are touched once, at the end (tuning on the test set is silent failure seven in lesson 4.3).

# %%
D = dnalab.load_or_make_family_dataset(n_baits=40, per_bait=2500)
X, y, fam = dnalab.encode_interleaved(D["bait"], D["prey"]), D["y"], D["family"]
fams = np.random.default_rng(0).permutation(np.unique(fam))
tr, va, te = (np.where(np.isin(fam, f))[0] for f in (fams[:28], fams[28:32], fams[32:]))
tr = np.random.default_rng(0).choice(tr, N_TRAIN, replace=False)
print(f"train {len(tr):,}, validation {len(va):,}, test {len(te):,} pairs; baits per side 28 / 4 / 8")

# %% [markdown]
# ## 2. Build: the objective
# `objective(trial)` samples learning rate (log scale, 1e-4 to 1e-2), dropout (0 to 0.5), filters (16, 32, 64 or 128) and width
# (32 to 256), builds `dnalab.PairCNN`, trains it with `dnalab.train` for up to `MAX_EPOCHS` (patience 2), and returns
# validation ROC area. Pass `on_epoch` a function that reports the validation loss to the trial and raises `optuna.TrialPruned`
# when `trial.should_prune()`: that is what lets the pruner stop weak trials after an epoch or two. Record the parameter count with
# `trial.set_user_attr`.

# %%
#<ref
def objective(trial):
    cfg = dict(filters=trial.suggest_categorical("filters", [16, 32, 64, 128]), width=trial.suggest_int("width", 32, 256, log=True),
               dropout=trial.suggest_float("dropout", 0.0, 0.5))
    lr = trial.suggest_float("lr", 1e-4, 1e-2, log=True)
    dnalab.set_seed(trial.number); m = dnalab.PairCNN(**cfg); trial.set_user_attr("params", dnalab.count_params(m))
    def on_epoch(ep, val_loss):
        trial.report(-val_loss, ep)
        if trial.should_prune(): raise optuna.TrialPruned()
    dnalab.train(m, X[tr], y[tr], X[va], y[va], epochs=MAX_EPOCHS, lr=lr, patience=2, log=None, on_epoch=on_epoch)
    return roc_auc_score(y[va], dnalab.predict(m, X[va]))
#>
#<start
objective = None   # Build: objective(trial) -> validation ROC area, as described above
#>

# %% [markdown]
# ## 3. Run the search
# The successive-halving pruner is the idea behind ASHA: start many trials cheaply, and let only the promising ones keep training.

# %%
if ready(objective):
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=0),
                                pruner=optuna.pruners.SuccessiveHalvingPruner(min_resource=2, reduction_factor=2))
    t0 = time.time(); study.optimize(objective, n_trials=N_TRIALS)
    done = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
    print(f"{len(study.trials)} trials in {time.time() - t0:.0f} s: {len(done)} completed, {len(study.trials) - len(done)} pruned")
    print("best validation ROC area", round(study.best_value, 4), "with", study.best_params)
    plt.figure(figsize=(5, 3)); plt.scatter([t.user_attrs["params"] for t in done], [t.value for t in done])
    plt.xscale("log"); plt.xlabel("parameters"); plt.ylabel("validation ROC area"); plt.title("completed trials"); plt.show()

# %% [markdown]
# ## 4. Build: retrain the best, then a model a quarter of its size
# Retrain the best configuration (a fresh seed, full epochs). Then write `quarter_config(cfg)` that returns a configuration with
# about a quarter of the parameters (shrink filters, width or both; check with `dnalab.count_params`) and train that too.

# %%
def fit(cfg, lr, seed=0):
    dnalab.set_seed(seed); m = dnalab.PairCNN(**cfg)
    dnalab.train(m, X[tr], y[tr], X[va], y[va], epochs=MAX_EPOCHS + 2, lr=lr, patience=2, log=None); return m
#<ref
def quarter_config(cfg):
    target = dnalab.count_params(dnalab.PairCNN(**cfg)) / 4; best = None
    for f in (8, 16, 24, 32, 48, 64, 96, 128):
        for w in (16, 24, 32, 48, 64, 96, 128, 192, 256):
            c = dict(cfg, filters=f, width=w); n = dnalab.count_params(dnalab.PairCNN(**c))
            if best is None or abs(np.log(n / target)) < abs(np.log(best[0] / target)): best = (n, c)
    return best[1]
#>
#<start
quarter_config = None   # Build: quarter_config(cfg) -> a dict like cfg with about a quarter of the parameters
#>
models = {}
if ready(objective, quarter_config):
    bp = study.best_params; best_cfg = {k: bp[k] for k in ("filters", "width", "dropout")}
    q_cfg = quarter_config(best_cfg)
    models["best"], models["quarter"] = fit(best_cfg, bp["lr"]), fit(q_cfg, bp["lr"])
    for k, m in models.items(): print(f"{k}: {dnalab.count_params(m):,} parameters, config {q_cfg if k == 'quarter' else best_cfg}")

# %% [markdown]
# ## 5. Build: CPU inference time
# Write `cpu_ms_per_10k(model, X)`: the median wall-clock time to predict 10,000 pairs on one CPU thread, in milliseconds, over
# a few repeats after one warm-up. (Time it in evaluation mode, with gradients off.)

# %%
#<ref
def cpu_ms_per_10k(model, X, repeats=5):
    n0 = torch.get_num_threads(); torch.set_num_threads(1); model.eval(); x = torch.as_tensor(X[:10_000]); ts = []
    with torch.no_grad():
        model(x)
        for _ in range(repeats):
            t0 = time.perf_counter(); model(x); ts.append(1000 * (time.perf_counter() - t0))
    torch.set_num_threads(n0); return float(np.median(ts))
#>
#<start
cpu_ms_per_10k = None   # Build: cpu_ms_per_10k(model, X) -> milliseconds per 10,000 pairs on one CPU thread
#>

# %% [markdown]
# ## 6. Accuracy against size and against speed, on the test baits (once)

# %%
if ready(objective, quarter_config, cpu_ms_per_10k):
    rows = []
    for k, m in models.items():
        p = dnalab.predict(m, X[te]); rows.append((k, dnalab.count_params(m), cpu_ms_per_10k(m, X[te]), dnalab.accuracy(p, y[te]), roc_auc_score(y[te], p)))
        print(f"{k:8s} {rows[-1][1]:>9,} parameters  {rows[-1][2]:7.1f} ms per 10k pairs  test accuracy {rows[-1][3]:.3f}  ROC area {rows[-1][4]:.3f}")
    fig, ax = plt.subplots(1, 2, figsize=(8, 3))
    for k, n, ms, acc, auc in rows:
        ax[0].scatter(n, acc); ax[0].annotate(k, (n, acc)); ax[1].scatter(ms, acc); ax[1].annotate(k, (ms, acc))
    ax[0].set_xscale("log"); ax[0].set_xlabel("parameters"); ax[1].set_xlabel("CPU ms per 10,000 pairs"); ax[0].set_ylabel("test accuracy")
    plt.tight_layout(); plt.show()

# %% [markdown]
# **Say it aloud:** one sentence linking this to DNA. (For example: if a quarter-size model loses almost nothing, what does that
# say about how much of the binding problem the big one was using?)
