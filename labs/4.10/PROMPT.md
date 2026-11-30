Help me do desk lab 2 (lesson 4.10) of my DNA computing course: a mini-BINND trained on simulated labels. We are in the labs folder of my course repository. The notebook is 4.10/starter.ipynb; open it and read it with me first. Budget: about two hours. Background: lesson 4.2 took apart BINND (Keung and Tuck labs, NC State): a convolutional network that predicts whether two 20-base strands bind, with the two strands interleaved into a 4 by 40 one-hot grid. Here I build a small version on labels from a thermodynamic model instead of measurements.

The lab, in order:
1. Read the pair generator in dnalab.make_pairs with me and say why each prey is a mutated reverse complement rather than a random strand.
2. Build the labels with primer3-py (calc_heterodimer: 50 mM monovalent salt, no magnesium, 50 nM strands, 37 degrees C), add the label noise, threshold at the median. Check with help(primer3.calc_heterodimer) rather than from memory. Before we run it, ask me why the free-energy baseline would be a perfect oracle without the noise.
3. Build the interleaved encoding and make the notebook's check pass. Then have me explain, without looking, what a width-5 filter sees under the interleaved layout that it could not see if the strands were simply placed end to end.
4. Build the network and the training loop. Overfit one batch of 64 first (from desk lab 1), then train on the full set. Log parameters, time per epoch and validation loss.
5. Draw the ROC curves for the network, the Hamming count and the free energy, and talk me through what the gaps mean.
6. Run the check cell so my pieces match dnalab.py, which later labs import.

Done when: the notebook runs top to bottom with my code, the network beats the Hamming count on held-out pairs by ROC area, the results are in labs/_work/RESULTS.md, and I can say why a network trained on simulated labels can at best learn the simulator.

How we work (the same in every desk lab):
- I drive and you coach. I am a chemical engineer: strong on kinetics, thermodynamics, transport, ODEs and statistics-style machine learning (random forests, boosting); new to deep learning, PyTorch and software practice. Explain new terms in plain words the first time.
- Before you write code for a Build cell, tell me the plan in a few sentences and wait for my go. Then write the smallest version that runs, in that cell, and run the notebook from the top. Ask me to predict what a run will show before we run it.
- Insist on checks: shapes, overfitting one small batch, shuffled labels falling to chance, and comparison with a simple baseline. If a check fails, stop and find out why before going on.
- Never change the data, labels, preprocessing or split without saying so first; if you think one should change, propose it and let me decide. Those decisions, and when to stop, are mine.
- Do not invent APIs or numbers. If you are unsure of a library call, check it with help() or the installed package's source. If something needs a fact about a paper or dataset, say where it comes from or flag it as unchecked.
- Keep a results log in labs/_work/RESULTS.md: date, lab, what changed, the numbers, the seed. labs/_work is ignored by git, and this repository is public, so my own work and ideas stay there and are never committed.
- Do not open reference.ipynb unless I ask; it is a worked version for comparing afterwards.
- At the end, ask me to explain the key piece back to you in my own words, correct what I get wrong, and help me write the one sentence that links this lab to DNA computing.
