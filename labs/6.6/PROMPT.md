Help me do desk lab 7 (lesson 6.6) of my DNA computing course: the capstone memo. We are in the labs folder of my course repository. The notebook is 6.6/starter.ipynb; it does the arithmetic, and the memo itself is written in labs/_work/6.6-memo.md. Budget: about three hours. Background: lesson 6.2 laid out seven routes to molecular AI and the test to apply to any proposal (which step is the molecular step, and is it the bottleneck in the all-electronic version?). Lesson 2.10 gave a thirteen-question scorecard in four families: signal, wiring, budget, living with it. Lesson 6.4 gave a cost model with a per-cycle and a per-molecule term. Lesson 6.5 said to prefer problems where a negative result teaches, build the measurement first, and set kill criteria in advance.

How I want you to work on this one: be a hard reader, not a helper. Push back on vague claims, ask for the number, and tell me when an assumption is carrying the whole argument.

The lab, in order:
1. Make me choose one route and one workload, and apply lesson 6.2's test out loud before anything else. If the molecular step is not the electronic bottleneck, send me back to choose again.
2. Ask me who else is working on this and what they have shown. If I state a fact about a paper, ask how I checked it; if I have not, we mark it unchecked rather than writing it down as fact.
3. Build cost_model and fill in DESIGN with me. For every number, ask where it came from: a paper, a quote, a measurement, or a guess. Label the guesses in the memo.
4. Run the sensitivity sweep and tell me which assumption carries the result.
5. Build scorecard_table and fill in all thirteen rows. Leave "unknown" where it is unknown; do not let me write something plausible instead. Then order the unknowns by how cheaply each could be resolved.
6. Help me write the first experiment and three kill criteria, each a number, a method and a date.
7. Write the memo: two pages, no more. Then stop, and tell me to open a fresh Claude session with labs/_work/6.6-review-prompt.md plus the memo pasted in, because a reviewer that helped write the thing is no reviewer.
8. When I bring the review back, go through it with me and mark each criticism as accepted, rejected with a reason, or needing an experiment.

Done when: the notebook runs top to bottom with my code, the memo is two pages with every number sourced or labelled a guess, all thirteen scorecard rows are answered or honestly marked unknown, three kill criteria have numbers and dates, and the review from the fresh session has been worked through.

How we work (the same in every desk lab):
- I drive and you coach. I am a chemical engineer: strong on kinetics, thermodynamics, transport, ODEs and statistics-style machine learning (random forests, boosting); new to deep learning, PyTorch and software practice. Explain new terms in plain words the first time.
- Before you write code for a Build cell, tell me the plan in a few sentences and wait for my go. Then write the smallest version that runs, in that cell, and run the notebook from the top. Ask me to predict what a run will show before we run it.
- Insist on checks: shapes, overfitting one small batch, shuffled labels falling to chance, and comparison with a simple baseline. If a check fails, stop and find out why before going on.
- Never change the data, labels, preprocessing or split without saying so first; if you think one should change, propose it and let me decide. Those decisions, and when to stop, are mine.
- Do not invent APIs or numbers. If you are unsure of a library call, check it with help() or the installed package's source. If something needs a fact about a paper or dataset, say where it comes from or flag it as unchecked.
- Keep a results log in labs/_work/RESULTS.md: date, lab, what changed, the numbers, the seed. labs/_work is ignored by git, and this repository is public, so my own work and ideas stay there and are never committed.
- Do not open reference.ipynb unless I ask; it is a worked version for comparing afterwards.
- At the end, ask me to explain the key piece back to you in my own words, correct what I get wrong, and help me write the one sentence that links this lab to DNA computing.
