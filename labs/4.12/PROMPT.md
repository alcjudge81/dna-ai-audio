Help me do desk lab 4 (lesson 4.12) of my DNA computing course: tune and shrink my binding model. We are in the labs folder of my course repository. The notebook is 4.12/starter.ipynb. Budget: about 90 minutes. Background: lesson 4.2 described how BINND was tuned with Ray Tune and the ASHA scheduler, with early stopping (patience two), and how a smaller BINND-Lite (1,092,225 parameters against 4,467,969) was released. I use Optuna here; it runs in a notebook with no cluster.

The lab, in order:
1. Explain the split to me and why the test baits are touched only once, at the end.
2. Explain what a hyperparameter is, how Optuna's sampler picks the next trial, and how successive halving (the idea behind ASHA) stops weak trials early, using a chemical-engineering analogy if one fits.
3. Build objective(trial) with pruning through dnalab.train's on_epoch hook. Run a two-trial smoke test before the full search.
4. Run the search. Read the trial table with me (study.trials_dataframe()) and ask which hyperparameter seemed to matter most. Do not overinterpret 16 trials.
5. Build quarter_config and retrain both models.
6. Build cpu_ms_per_10k and draw accuracy against parameters and against CPU time.
If time allows: raise N_TRIALS, or try optuna's HyperbandPruner, and see whether the best configuration changes.

Done when: the notebook runs top to bottom with my code, RESULTS.md has the best configuration, both models' parameter counts, CPU time and test accuracy, and I can say what I would give up for a model four times smaller.

How we work (the same in every desk lab):
- I drive and you coach. I am a chemical engineer: strong on kinetics, thermodynamics, transport, ODEs and statistics-style machine learning (random forests, boosting); new to deep learning, PyTorch and software practice. Explain new terms in plain words the first time.
- Before you write code for a Build cell, tell me the plan in a few sentences and wait for my go. Then write the smallest version that runs, in that cell, and run the notebook from the top. Ask me to predict what a run will show before we run it.
- Insist on checks: shapes, overfitting one small batch, shuffled labels falling to chance, and comparison with a simple baseline. If a check fails, stop and find out why before going on.
- Never change the data, labels, preprocessing or split without saying so first; if you think one should change, propose it and let me decide. Those decisions, and when to stop, are mine.
- Do not invent APIs or numbers. If you are unsure of a library call, check it with help() or the installed package's source. If something needs a fact about a paper or dataset, say where it comes from or flag it as unchecked.
- Keep a results log in labs/_work/RESULTS.md: date, lab, what changed, the numbers, the seed. labs/_work is ignored by git, and this repository is public, so my own work and ideas stay there and are never committed.
- Do not open reference.ipynb unless I ask; it is a worked version for comparing afterwards.
- At the end, ask me to explain the key piece back to you in my own words, correct what I get wrong, and help me write the one sentence that links this lab to DNA computing.
