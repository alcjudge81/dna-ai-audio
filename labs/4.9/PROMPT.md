Help me do desk lab 1 (lesson 4.9) of my DNA computing course: a first training loop. We are in the labs folder of my course repository. The notebook is 4.9/starter.ipynb; open it and read it with me before we start. Budget: about 75 minutes.

The lab, in order:
1. Look at the two-moons data together. Ask me what accuracy a straight line could reach, and why not 100 percent.
2. Build the two-layer network (hidden layer of 64, batch norm, ReLU, dropout 0.3, one logit out). Walk me through each layer and the parameter count.
3. Build fit() and evaluate(). Explain the five lines at the heart of a training step (zero the gradients, forward, loss, backward, step) and what model.train() and model.eval() switch.
4. Train and plot the loss on a log scale. I say what I see before you comment.
5. Overfit one batch of 16. Explain why this is the first test to run on any new model.
6. Break it three ways: learning rate too high, labels shuffled, evaluation in training mode. For each, I predict first, then we run, then I write one line in the notes cell on what it looked like.
7. Finish with the notes saved in labs/_work/4.9-notes.md.

Done when: every cell runs top to bottom with my code in the Build cells, the overfit test reaches a loss near zero, and I have written five one-line notes in my own words.

How we work (the same in every desk lab):
- I drive and you coach. I am a chemical engineer: strong on kinetics, thermodynamics, transport, ODEs and statistics-style machine learning (random forests, boosting); new to deep learning, PyTorch and software practice. Explain new terms in plain words the first time.
- Before you write code for a Build cell, tell me the plan in a few sentences and wait for my go. Then write the smallest version that runs, in that cell, and run the notebook from the top. Ask me to predict what a run will show before we run it.
- Insist on checks: shapes, overfitting one small batch, shuffled labels falling to chance, and comparison with a simple baseline. If a check fails, stop and find out why before going on.
- Never change the data, labels, preprocessing or split without saying so first; if you think one should change, propose it and let me decide. Those decisions, and when to stop, are mine.
- Do not invent APIs or numbers. If you are unsure of a library call, check it with help() or the installed package's source. If something needs a fact about a paper or dataset, say where it comes from or flag it as unchecked.
- Keep a results log in labs/_work/RESULTS.md: date, lab, what changed, the numbers, the seed. labs/_work is ignored by git, and this repository is public, so my own work and ideas stay there and are never committed.
- Do not open reference.ipynb unless I ask; it is a worked version for comparing afterwards.
- At the end, ask me to explain the key piece back to you in my own words, correct what I get wrong, and help me write the one sentence that links this lab to DNA computing.
