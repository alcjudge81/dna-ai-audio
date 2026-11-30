# %% [markdown]
# # Desk lab 6 (4.15, depth): a neural network made of reactions (starter)
#
# **Goal.** Write the mass-action equations for a three-class winner-take-all network (weighted sum, pairwise annihilation,
# read-out), integrate them with SciPy, and set the weights from averaged patterns. Then rewrite the integrator in PyTorch and
# fit the weight concentrations by gradient descent through the simulation: physics-aware training for chemistry, route two of
# lesson 6.2 in miniature. About two and a half hours.
#
# **What this is and is not.** It is a formal reaction network in the spirit of the 2018 winner-take-all network (lesson 5.8),
# written at the level of idealised reactions, not strand-displacement steps. The rate constants and concentrations are
# illustrative choices that make the simulation run in seconds; they sit inside the range lesson 5.2 gave for strand displacement
# (up to a few million per molar per second), but they are not measured values for any real circuit.
#
# **How to work.** Open Claude Code in the `labs` folder and paste `4.15/PROMPT.md`. Cells marked **Build** are yours.

# %%
import time, numpy as np, torch, matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
torch.manual_seed(0); rng = np.random.default_rng(0)

def ready(*things):
    if any(t is None for t in things):
        print("Not built yet: finish the Build cells above, then re-run this one."); return False
    return True

# %% [markdown]
# ## 1. Patterns
# Three classes of 6 by 6 binary images: an L, a T and an X. A test pattern is a class image with about a third of its 36 bits
# flipped at random. Each "on" pixel becomes an input strand at 100 nM; "off" pixels are absent.

# %%
def img(rows): return np.array([[c == "#" for c in r] for r in rows], float).ravel()
P = np.stack([img(["#.....", "#.....", "#.....", "#.....", "#.....", "######"]),
              img(["######", "..#...", "..#...", "..#...", "..#...", "..#..."]),
              img(["#....#", ".#..#.", "..##..", "..##..", ".#..#.", "#....#"])])
NAMES, NP = ["L", "T", "X"], 36
def noisy(c, n, flip):
    x = np.repeat(P[c][None], n, 0); m = rng.random(x.shape) < flip; x[m] = 1 - x[m]; return x
FLIP = 0.32
Xavg, yavg = np.concatenate([noisy(c, 30, 0.1) for c in range(3)]), np.repeat(np.arange(3), 30)     # for averaging
Xfit, yfit = np.concatenate([noisy(c, 150, FLIP) for c in range(3)]), np.repeat(np.arange(3), 150)    # for gradient descent
Xte, yte = np.concatenate([noisy(c, 100, FLIP) for c in range(3)]), np.repeat(np.arange(3), 100)    # held out
fig, ax = plt.subplots(1, 6, figsize=(9, 1.6))
for i, a in enumerate(ax): a.imshow((P[i] if i < 3 else Xte[(i - 3) * 100]).reshape(6, 6), cmap="Greys"); a.axis("off")
ax[0].set_title("classes", loc="left"); ax[3].set_title("noisy test patterns", loc="left"); plt.show()

# %% [markdown]
# ## 2. The reactions
# Species: inputs X_i (one per pixel, held constant), weight molecules W_ij (pixel i, class j), sums S_j, reporters R_j, outputs Y_j.
#
# 1. **Weighted sum.** X_i + W_ij -> X_i + S_j, rate constant k_w,j. Each weight molecule meets its input and becomes one sum
#    molecule, so if it runs to completion S_j counts the weight on the pixels that are on. The input acts as a catalyst here: an
#    idealisation.
# 2. **Pairwise annihilation.** S_j + S_k -> nothing, for every j different from k, rate constant k_a. The largest sum survives.
# 3. **Read-out.** S_j + R_j -> S_j + Y_j, rate constant k_r: the surviving sum turns reporter into signal.
#
# One quirk is built in on purpose: the class-X weight molecules react at a fifth of the rate of the others (sequence
# dependence of this kind is real in strand displacement; the factor here is invented). The averaged weights below know nothing
# about it. Total weight is fixed at 300 nM (100 per class to start): the dilution law in miniature.

# %%
X0, KA, KR, R0, WTOT, T_END = 100.0, 1e-3, 2e-4, 100.0, 100.0, 600.0     # nM, per nM per second, nM, nM, seconds
KW = np.array([1e-4, 1e-4, 0.2e-4])                                       # per nM per second, one per class (the quirk)

# %% [markdown]
# ## 3. Build: weights from averaged patterns
# `weights_from_average(X, y)` returns a 36 by 3 array: for class j, the mean of that class's patterns, scaled so the column sums
# to `WTOT`. This is how the 2018 network's weights were set: in software, from averages, then made as concentrations.

# %%
#<ref
def weights_from_average(X, y):
    W = np.stack([X[y == j].mean(0) for j in range(3)], 1)
    return WTOT * W / W.sum(0)
#>
#<start
weights_from_average = None   # Build: weights_from_average(X, y) -> (36, 3) array, each column summing to WTOT
#>

# %% [markdown]
# ## 4. Build: the mass-action right-hand side, and integrate with SciPy
# `rhs(t, s, x)` returns ds/dt for the state vector s = [W (36 x 3, flattened row by row), S (3), R (3), Y (3)], given the 0/1
# pattern x. Use mass action: each rate is the rate constant times the product of the reactant concentrations. The helper
# below integrates it with LSODA (a solver that switches to a stiff method when it needs to) and returns the final Y.

# %%
#<ref
def rhs(t, s, x):
    W = s[:NP * 3].reshape(NP, 3); S = s[NP * 3:NP * 3 + 3]; R = s[NP * 3 + 3:NP * 3 + 6]
    dW = -KW * (X0 * x)[:, None] * W                # weighted sum: weight molecules consumed...
    dS = -dW.sum(0) - KA * S * (S.sum() - S)        # ...sum molecules made; annihilation against every other sum
    dR = -KR * S * R                                # read-out: reporter turned into output
    return np.concatenate([dW.ravel(), dS, dR, -dR])
#>
#<start
rhs = None   # Build: rhs(t, s, x) -> ds/dt as a flat array, same layout as s
#>
def simulate_scipy(W, x, dense=False):
    s0 = np.concatenate([W.ravel(), np.zeros(3), np.full(3, R0), np.zeros(3)])
    r = solve_ivp(rhs, (0, T_END), s0, args=(x,), method="LSODA", rtol=1e-6, atol=1e-6, dense_output=dense)
    return r if dense else r.y[-3:, -1]

if ready(weights_from_average, rhs):
    W_avg = weights_from_average(Xavg, yavg)
    r = simulate_scipy(W_avg, Xte[0], dense=True); t = np.linspace(0, T_END, 300); s = r.sol(t)
    fig, ax = plt.subplots(1, 2, figsize=(9, 3))
    for j in range(3): ax[0].plot(t, s[NP * 3 + j], label=f"S {NAMES[j]}"); ax[1].plot(t, s[NP * 3 + 6 + j], label=f"Y {NAMES[j]}")
    ax[0].set_title("sums race and annihilate"); ax[1].set_title("outputs"); [a.set_xlabel("seconds") or a.legend() for a in ax]; plt.show()
    t0 = time.time(); Y_avg = np.array([simulate_scipy(W_avg, x) for x in Xte])
    print(f"averaged weights, SciPy: test accuracy {(Y_avg.argmax(1) == yte).mean():.3f} on {len(yte)} patterns ({time.time() - t0:.0f} s)")
    KW_save = KW.copy(); KW[:] = 1e-4
    print(f"   the same weights with no quirk (all k_w equal): {(np.array([simulate_scipy(W_avg, x) for x in Xte]).argmax(1) == yte).mean():.3f}")
    KW[:] = KW_save

# %% [markdown]
# ## 5. Build: the same simulation in PyTorch
# `simulate_torch(W, X)` integrates a whole batch of patterns at once with a fixed-step fourth-order Runge-Kutta scheme (step 2
# seconds), using only torch operations, so gradients can flow back to W. Returns Y at `T_END`, shape (batch, 3). Check it
# against SciPy before trusting it; the cell below does.

# %%
KW_t = torch.tensor(KW, dtype=torch.float32)
#<ref
def simulate_torch(W, X, dt=2.0):
    xin = X0 * X[:, :, None]                                     # (batch, 36, 1)
    def f(W, S, R):
        dW = -KW_t * xin * W
        dS = -dW.sum(1) - KA * S * (S.sum(1, keepdim=True) - S)
        return dW, dS, -KR * S * R
    state = (W.expand(len(X), NP, 3), torch.zeros(len(X), 3), torch.full((len(X), 3), R0))
    Y = torch.zeros(len(X), 3)
    for _ in range(int(T_END / dt)):
        k1 = f(*state); k2 = f(*(a + dt / 2 * b for a, b in zip(state, k1)))
        k3 = f(*(a + dt / 2 * b for a, b in zip(state, k2))); k4 = f(*(a + dt * b for a, b in zip(state, k3)))
        step = [dt / 6 * (a + 2 * b + 2 * c + d) for a, b, c, d in zip(k1, k2, k3, k4)]
        state = tuple(a + s for a, s in zip(state, step)); Y = Y - step[2]
    return Y
#>
#<start
simulate_torch = None   # Build: simulate_torch(W, X) -> (batch, 3) outputs Y at T_END, torch only, RK4 with dt = 2 s
#>
Xte_t, Xfit_t, yfit_t = torch.tensor(Xte, dtype=torch.float32), torch.tensor(Xfit, dtype=torch.float32), torch.tensor(yfit)
if ready(weights_from_average, rhs, simulate_torch):
    Yt = simulate_torch(torch.tensor(W_avg, dtype=torch.float32), Xte_t).detach().numpy()
    print(f"largest difference from SciPy: {np.abs(Yt - Y_avg).max():.2e} nM; same predictions: {(Yt.argmax(1) == Y_avg.argmax(1)).mean():.3f}")

# %% [markdown]
# ## 6. Build: train the concentrations by gradient descent through the simulation
# Parameterise W as `softplus(theta)` scaled so all 108 weight concentrations add up to 300 nM: weights stay positive, the total
# budget is the same as before, but training may move concentration from one class to another. Start theta from the averaged weights. Loss: cross-entropy on Y / 5 (a temperature, in nM) against the true class, on
# the `Xfit` patterns. Adam, learning rate 0.03, about 30 steps on the whole batch. Track held-out accuracy every few steps.

# %%
def W_of(theta):
    w = torch.nn.functional.softplus(theta); return 3 * WTOT * w / w.sum()
#<ref
def train_concentrations(W0, steps=30, lr=0.03):
    theta = torch.tensor(np.log(np.expm1(np.maximum(W0, 1e-3))), dtype=torch.float32, requires_grad=True)
    opt = torch.optim.Adam([theta], lr=lr); hist = []
    for step in range(steps):
        opt.zero_grad(); loss = torch.nn.functional.cross_entropy(simulate_torch(W_of(theta), Xfit_t) / 5.0, yfit_t)
        loss.backward(); opt.step()
        if step % 8 == 0 or step == steps - 1:
            with torch.no_grad(): acc = (simulate_torch(W_of(theta), Xte_t).argmax(1).numpy() == yte).mean()
            hist.append((step, loss.item(), acc)); print(f"step {step}: loss {loss.item():.3f}, held-out accuracy {acc:.3f}")
    return W_of(theta).detach().numpy(), hist
#>
#<start
train_concentrations = None   # Build: train_concentrations(W0) -> (trained W as a (36, 3) array, history)
#>
if ready(weights_from_average, rhs, simulate_torch, train_concentrations):
    t0 = time.time(); W_fit, hist = train_concentrations(W_avg); print(f"trained in {time.time() - t0:.0f} s")
    Y_fit = np.array([simulate_scipy(W_fit, x) for x in Xte])
    print(f"held-out accuracy, checked with SciPy: averaged weights {(Y_avg.argmax(1) == yte).mean():.3f}, "
          f"trained weights {(Y_fit.argmax(1) == yte).mean():.3f}")
    print("total weight per class, nM: averaged", np.round(W_avg.sum(0), 1), " trained", np.round(W_fit.sum(0), 1))
    fig, ax = plt.subplots(2, 3, figsize=(7, 4.5))
    for j in range(3):
        ax[0, j].imshow(W_avg[:, j].reshape(6, 6), cmap="viridis"); ax[0, j].set_title(f"averaged {NAMES[j]}", fontsize=9)
        ax[1, j].imshow(W_fit[:, j].reshape(6, 6), cmap="viridis"); ax[1, j].set_title(f"trained {NAMES[j]}", fontsize=9)
    [a.axis("off") for a in ax.ravel()]; plt.tight_layout(); plt.show()

# %% [markdown]
# **Say it aloud:** one sentence linking this to DNA. (For example: the trained weights compensated for a slow class that the
# averages ignored. In a real tube, where would the gradient come from, and what would have to be measured each round?)
