Help me do desk lab 3 (lesson 4.11) of my DNA computing course: evaluate my binding model the way a sceptical reviewer would. We are in the labs folder of my course repository. The notebook is 4.11/starter.ipynb. From this lab on, the pieces I built in desk lab 2 come from dnalab.py: read that file with me first, and point out anything that differs from what I built. Budget: about two hours. Background: lesson 4.2 listed BINND's limits, among them a random split (the same 26 baits in training and test, checked by 3-mer Jaccard) and a generalisation gap when few baits are used for training. Lesson 4.3 listed ten silent failures; leakage between train and test is the first.

The lab, in order:
1. Look at the BINND-shaped dataset (40 baits by 2,500 preys) and ask me what a random split leaks.
2. Build split_by_bait so whole baits are held out. Add an assert that no bait crosses sides.
3. Build nn_jaccard with matrix products, and compare the two splits. Ask me to explain the numbers for baits and for preys separately.
4. Train one model per split. I predict the gap first.
5. Build the confusion table across thresholds and discuss which threshold I would choose to pick strands for an orthogonal set, where a false "unbound" is costly.
6. Build the calibration check and the expected calibration error.
7. Run the five-seed ablation of interleaved against concatenated encoding on the held-out-bait split. Help me decide whether the difference is real, using the paired differences, not one run.
If time allows: replace the bait split with clustering by k-mer profile (k-means on dnalab.kmer_matrix) and see whether it changes the story.

Done when: the notebook runs top to bottom with my code, RESULTS.md has both splits, the confusion table, the calibration error and the ablation with its spread, and I can say in two sentences why a random split flatters a binding model.

How we work (the same in every desk lab):
- I drive and you coach. I am a chemical engineer: strong on kinetics, thermodynamics, transport, ODEs and statistics-style machine learning (random forests, boosting); new to deep learning, PyTorch and software practice. Explain new terms in plain words the first time.
- Before you write code for a Build cell, tell me the plan in a few sentences and wait for my go. Then write the smallest version that runs, in that cell, and run the notebook from the top. Ask me to predict what a run will show before we run it.
- Insist on checks: shapes, overfitting one small batch, shuffled labels falling to chance, and comparison with a simple baseline. If a check fails, stop and find out why before going on.
- Never change the data, labels, preprocessing or split without saying so first; if you think one should change, propose it and let me decide. Those decisions, and when to stop, are mine.
- Do not invent APIs or numbers. If you are unsure of a library call, check it with help() or the installed package's source. If something needs a fact about a paper or dataset, say where it comes from or flag it as unchecked.
- Keep a results log in labs/_work/RESULTS.md: date, lab, what changed, the numbers, the seed. labs/_work is ignored by git, and this repository is public, so my own work and ideas stay there and are never committed.
- Do not open reference.ipynb unless I ask; it is a worked version for comparing afterwards.
- At the end, ask me to explain the key piece back to you in my own words, correct what I get wrong, and help me write the one sentence that links this lab to DNA computing.
