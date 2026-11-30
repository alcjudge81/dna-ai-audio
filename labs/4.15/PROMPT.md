Help me do desk lab 6 (lesson 4.15, depth) of my DNA computing course: a neural network made of reactions, trained by gradient descent through its own simulation. We are in the labs folder of my course repository. The notebook is 4.15/starter.ipynb. Budget: about two and a half hours. Background: lesson 5.8 covered the 2018 winner-take-all DNA network (weighted sums per class, pairwise annihilation until one remains, restoration reports it; weights computed in software from averaged patterns). Lesson 6.2 called "put the tube in the training loop" route two: a differentiable model of the reactions works out how to adjust concentrations. This is my home ground (mass action, ODEs, stiffness), so push me on the machine-learning half and let me lead on the kinetics.

The lab, in order:
1. Read the reaction list in the notebook with me. Ask me to write the rate equations for W, S, R and Y in words before any code, and to say which reaction makes the system stiff.
2. Build weights_from_average.
3. Build rhs and run the SciPy simulation. Look at the time courses together: sums racing, annihilating, one surviving. Then compare accuracy with and without the built-in quirk (class X's weight molecules react at a fifth of the rate).
4. Build simulate_torch (fixed-step fourth-order Runge-Kutta, dt 2 s) and make it agree with SciPy. Ask me why a fixed step is used here instead of an adaptive solver, and what would break if dt were too large.
5. Build train_concentrations: softplus parameters, a shared 300 nM budget, cross-entropy on the outputs, Adam. Explain how autograd gets a gradient through 300 integration steps, and what it costs in memory.
6. Compare averaged and trained weights on held-out patterns (checked again with SciPy), and look at where the concentration moved.
If time allows: add leak (S_j appearing slowly with no input) or a reporter that runs out, and see whether training can absorb it; or try the adjoint method (torchdiffeq, if installed) instead of backpropagating through the steps.

Done when: the notebook runs top to bottom with my code, the PyTorch and SciPy simulations agree to well under 1 nM, the trained weights beat the averaged ones on held-out patterns, and I can say what a real version of this loop would need from the wet lab each round.

How we work (the same in every desk lab):
- I drive and you coach. I am a chemical engineer: strong on kinetics, thermodynamics, transport, ODEs and statistics-style machine learning (random forests, boosting); new to deep learning, PyTorch and software practice. Explain new terms in plain words the first time.
- Before you write code for a Build cell, tell me the plan in a few sentences and wait for my go. Then write the smallest version that runs, in that cell, and run the notebook from the top. Ask me to predict what a run will show before we run it.
- Insist on checks: shapes, overfitting one small batch, shuffled labels falling to chance, and comparison with a simple baseline. If a check fails, stop and find out why before going on.
- Never change the data, labels, preprocessing or split without saying so first; if you think one should change, propose it and let me decide. Those decisions, and when to stop, are mine.
- Do not invent APIs or numbers. If you are unsure of a library call, check it with help() or the installed package's source. If something needs a fact about a paper or dataset, say where it comes from or flag it as unchecked.
- Keep a results log in labs/_work/RESULTS.md: date, lab, what changed, the numbers, the seed. labs/_work is ignored by git, and this repository is public, so my own work and ideas stay there and are never committed.
- Do not open reference.ipynb unless I ask; it is a worked version for comparing afterwards.
- At the end, ask me to explain the key piece back to you in my own words, correct what I get wrong, and help me write the one sentence that links this lab to DNA computing.
