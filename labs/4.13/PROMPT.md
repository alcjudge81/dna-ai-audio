Help me do desk lab 5 (lesson 4.13) of my DNA computing course: run the real BINND. We are in the labs folder of my course repository. The notebook is 4.13/starter.ipynb; its first cell clones github.com/dna-storage/BINND (MIT licence) into labs/_work/BINND. Budget: about two hours. Background: lesson 4.2 took the BINND paper apart (Keung and Tuck labs, NC State, 2026): 4,467,969 parameters, BINND-Lite 1,092,225; 83 percent accuracy and ROC area 0.88 on about 14.5 million test pairs; a 26 by 96 bait-prey network verified by pulldown; limits including 20-mers only, a binary label, one assay and a random split.

The lab, in order:
1. Read the clone with me: README.md, modelcard.md, src/networks/cnn.py and inference_demo/sample_inference.py. Explain the architecture layer by layer and compare it with my mini-BINND from lab 2.
2. Optionally build the repository's own environment as its README describes, in a terminal, and note anything that fails. The networks are plain PyTorch, so the labs environment can also load them.
3. Build binnd_predict. Check its encoding against sample_inference.encode_sequences on a few pairs before trusting it, and confirm the parameter counts match the paper.
4. Run it on the 26 by 96 matrix and read the heatmap with me: perfect partners, 3 and 6 mutations, random preys, off-target pairs.
5. Build load_public_subset from the demo test file and reproduce the ROC curve on a subset. Before we trust the number, help me find out whether those pairs could have been in the released model's training data, and say plainly if we cannot tell.
6. Fill in the findings and the discrepancies list: paper against repository, README against what happened, my numbers against the published ones, each with how it was checked.
If time allows: run BINND-Lite on the same pairs and compare accuracy and CPU time; check the model card's claim about perfectly complementary pairs on a sample of data/perfect_complementary_sequences/test.csv.

Done when: the notebook runs top to bottom with my code and the real model (no stand-in), the findings file in labs/_work lists at least three checked discrepancies or confirmations, and I can say what the reproduced ROC area does and does not show.

How we work (the same in every desk lab):
- I drive and you coach. I am a chemical engineer: strong on kinetics, thermodynamics, transport, ODEs and statistics-style machine learning (random forests, boosting); new to deep learning, PyTorch and software practice. Explain new terms in plain words the first time.
- Before you write code for a Build cell, tell me the plan in a few sentences and wait for my go. Then write the smallest version that runs, in that cell, and run the notebook from the top. Ask me to predict what a run will show before we run it.
- Insist on checks: shapes, overfitting one small batch, shuffled labels falling to chance, and comparison with a simple baseline. If a check fails, stop and find out why before going on.
- Never change the data, labels, preprocessing or split without saying so first; if you think one should change, propose it and let me decide. Those decisions, and when to stop, are mine.
- Do not invent APIs or numbers. If you are unsure of a library call, check it with help() or the installed package's source. If something needs a fact about a paper or dataset, say where it comes from or flag it as unchecked.
- Keep a results log in labs/_work/RESULTS.md: date, lab, what changed, the numbers, the seed. labs/_work is ignored by git, and this repository is public, so my own work and ideas stay there and are never committed.
- Do not open reference.ipynb unless I ask; it is a worked version for comparing afterwards.
- At the end, ask me to explain the key piece back to you in my own words, correct what I get wrong, and help me write the one sentence that links this lab to DNA computing.
