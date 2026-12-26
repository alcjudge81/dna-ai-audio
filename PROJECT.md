# DNA Computing Audio Course: project runbook

A personal audio curriculum for Alex (chemical engineering PhD student, Keung lab, NC State) on computing, analog versus digital
machines, how AI models are built, and molecular computing. This repository is the durable home of everything. It is public, so
nothing about Alex's own unpublished research ideas goes in it.

## What is where

| Path | What |
|---|---|
| `engine/syllabus_data.py` | The syllabus: every item, in order, Core or Depth, with lead-in text, links and NotebookLM prompts. Edit here. |
| `engine/briefs_data.py` | `STYLE` (rules for writing lesson scripts) and a brief for every custom lesson and desk lab. |
| `briefs.md`, `data/syllabus.json` | Generated copies of the two files above. |
| `scripts/<id>.txt` | Lesson scripts, written for the ear. The script is the master copy; audio is a render of it. |
| `audio/<id>.mp3` + `.json` | Rendered audio and its sidecar (duration, word count, and `spoken_sha256`: the SHA-256 of the script it was rendered from, after `engine/lexicon.tsv` was applied). |
| `feed.xml`, `index.html`, `cover.jpg` | The podcast feed and public page served by GitHub Pages from `main`. |
| `site/index.html` | The private course hub (a claude.ai artifact). `data/hub.json` holds its slug. |
| `labs/<id>/` | Desk labs: `PROMPT.md` (paste into Claude Code), `starter.ipynb`, `reference.ipynb`. Generated from `labs/_src/`. |
| `labs/dnalab.py` | The finished pieces of desk labs 1 and 2 (pair generation, free energies, encodings, the network, the training loop) that later labs import. `labs/_work/` is git-ignored: data, models and Alex's own notes and memo stay there. |
| `engine/listening.py` | The one listening order (`listening_order`, `episodes`) that both the feed and the hub use, with season and episode numbers. |
| `engine/build_obsidian.py` | Builds or updates Alex's Obsidian notes for the course (lesson, item, phase and paper notes) in a vault on Alex's computer. Alex's own notes never go in this repository. |
| `engine/*.py` | `tts_lib.py`, `listening.py`, `render_queue.py`, `build_hub.py`, `hub_batches.py`, `build_feed.py`, `split_bundle.py`, `make_cover.py`, `smoke.py`, `build_labs.py`. |

Feed address: `https://alcjudge81.github.io/dna-ai-audio/feed.xml` (Apple Podcasts: Library, the three-dot menu, Follow a Show by URL).
Since 11 December 2026 the hub shows both near the top in "Listen in a podcast app", a collapsible box closed by default (Alex, 11 Dec): the feed address with a Copy button, a link
to the podcast page (`https://alcjudge81.github.io/dna-ai-audio/`), and Apple's steps for iPhone or iPad and for Mac. The
addresses live in `PODCAST` in `engine/build_hub.py`; both were opened on 11 Dec 2026 (fetched: the page shows the feed address,
the feed is RSS 2.0 whose first item is "The map"). The steps come from Apple's support pages, read that day: iPhone guide
"Add shows by URL" (Library, More button, Follow a Show by URL, enter the URL, Follow) and the Mac Podcasts guide (File, Follow
a Show by URL).

## Set up a fresh session

```
pip install kokoro-onnx soundfile --break-system-packages
mkdir -p /home/claude/tts/models && cd /home/claude/tts/models
for f in kokoro-v1.0.fp16.onnx voices-v1.0.bin; do curl -sSL -o $f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f; done
```
Voices: A = `af_heart` (narrator), B = `am_michael` (short questions only). Rendering runs at about 1.75x real time on two cores.

## The loop

1. Write or edit `scripts/<id>.txt` following `STYLE`.
2. Render: `nohup python3 engine/render_queue.py > /dev/null 2>&1 &` (renders every script without an up-to-date MP3, in order;
   resumable; a `.failed` file marks a script that crashed). A long render needs the session kept alive with foreground waits.
   An MP3 is up to date when its sidecar's `spoken_sha256` matches the hash of the script after `lexicon.tsv` is applied
   (`tts_lib.spoken_sha256`); file times are ignored, so a fresh clone renders nothing new. A lexicon change therefore re-renders
   exactly the lessons whose spoken text it changes, and an edit that changes nothing spoken (line wrapping, `#` notes) re-renders
   nothing. `--dry-run` lists what would render and why, without rendering; run it after every lexicon edit. `--stamp <id>...`
   records the current hash for an existing MP3 without rendering; use it only when the existing audio is known to be right.
3. `python3 engine/build_feed.py && python3 engine/build_hub.py`
4. Commit and push `main` (Pages redeploys in a minute or two).
5. Republish the hub: `site/publish_files.json` lists the files for the artifact publish tool (patch mode, slug in `data/hub.json`).
   They come to about 190 MB and one publish takes at most 64 MB, so `python3 engine/hub_batches.py` splits them: publish
   `site/index.html` with batch 0 to the hub's URL, then each later batch to the same URL (files left out are kept).

## State on 16 November 2026

Done: syllabus (146 items), briefs for all 50 lessons and 7 desk labs, the tools above, the hub, and 21 lesson scripts (every keystone).
Scripts written so far are whatever is in `scripts/`. Everything else below is open.

Since then: all 50 lesson scripts are written (30 November 2026). Lead-ins (item 3) are the only scripts still missing.

## Remaining work, in order

1. **Render** all scripts in `scripts/`, rebuild feed and hub, push, republish the hub. DONE on 30 November 2026 for all 50 lessons (feed: 50 episodes); render every new script the same way.
2. **Write the remaining lesson scripts** from their briefs (any lesson id in `briefs_data.py` with no file in `scripts/`).
   Read `STYLE`, the brief, and the two neighbouring scripts first. Facts marked CHECKED in briefs were verified against the papers.
   Do not add figures that are not in the brief unless you verify them.
   DONE on 30 November 2026: all 29 remaining scripts written, so every lesson id in `briefs_data.py` now has a script.
   Conventions used, worth keeping for the lead-ins and any rewrite:
   Length matches scripts 1.1 and 5.10 at Alex's request: about 1,200 to 1,700 words, the range of the 21 earlier scripts, shorter than STYLE's.
   Quick recall answers the previous lesson in syllabus order; a core lesson after a depth lesson recalls the previous core lesson.
   Since 4 December 2026 the phase review (item 8) answers every closing question that no later quick recall answers.
   Facts used beyond a brief, and how each was checked, are listed in the commit message that added the script.
3. **Lead-ins**: for every item that is not a lesson or a lab, write `scripts/<id>.txt` of 60 to 120 words: say what it is and who made
   it, then the item's `why` text, then where the link is ('in this episode's notes and in the course hub'). For papers add the
   NotebookLM setting. Render them; `build_feed.py` already puts links in the episode notes.
   DONE 1 December 2026: all 93 lead-ins written, including the four depth items added under item 6 and all 93 rendered on 1 December 2026 (feed: 143 episodes). Each is voice A only and uses only the
   facts in the item's syllabus entry; papers end with the NotebookLM length and point to the hub's Copy prompt button.
   1 Dec 2026, at Alex's request so the feed alone covers the course: each paper's NotebookLM prompt (the same background plus
   focus as the hub's Copy prompt button) is now in its episode notes, and the seven desk labs (4.9 to 4.13, 4.15, 6.6) have
   spoken lead-ins of 100 to 120 words from their syllabus entry and `PROMPT.md`: what you build, how long, the question to
   answer at the end, and to paste the prompt file into Claude Code (4.9 also gives the one-time setup). Rendered on
   1 December 2026; the feed places them in syllabus order, after the lesson block they belong to.
4. **Direct links**: DONE on 25 November 2026. All eleven items (1.12, 1.13, 2.13, 2.14, 3.19, 3.24, 3.26, 3.27, 3.28, 5.37,
   5.57) now have direct links, each opened in a browser that day and marked `"opened", "25 Nov"`; no `search` links remain.
   New links must still be verified by opening the page; never add a link from memory.
5. **Desk labs**: DONE on 30 November 2026. All seven labs (4.9, 4.10, 4.11, 4.12, 4.13, 4.15, 6.6) have a prompt and a
   starter and reference notebook under `labs/<id>/`, and each lab item in the syllabus links to its folder on GitHub.
   Edit `labs/_src/<id>.py` and `<id>.prompt.md`, then `python3 engine/build_labs.py --run`, which rebuilds all 14 notebooks and
   runs each top to bottom (about 16 minutes on four cores; labs 3 and 4 are the slow ones). All 14 ran clean on 30 November 2026.
   Labs 1 to 5 build towards BINND: lab 5 clones `github.com/dna-storage/BINND` (MIT) and runs its released weights
   (`inference_demo/BINND.pt`, 4,467,969 parameters), which gave ROC area 0.881 on 20,000 pairs of the repository's demo test
   set, against 0.88 in its model card. Labs need `pip install -r labs/requirements.txt` (torch, primer3-py, optuna, scipy,
   scikit-learn, matplotlib, jupyter); everything runs on a laptop CPU.
6. **Depth to consider adding** (verify first): one or two audio-native episodes on analog in-memory or neuromorphic chips for
   Phase 2; recorded talks by Lulu Qian, Erik Winfree and David Soloveichik for Phase 5.
   DONE 1 December 2026: added 2.19 (Mihai Petrovici on neuromorphic computing, Theoretical Neuroscience Podcast, Sept 2026),
   2.20 (Dave Fick of Mythic on analog AI chips, Industrial IoT Spotlight, Aug 2023), 5.58 (Erik Winfree on Sean Carroll's
   Mindscape, Oct 2026, a depth pick) and 5.59 (Lulu Qian's Imperial College seminar, Dec 2020). Every link opened in a browser
   on 1 Dec. Dropped: a re-upload of the Qian seminar (Axial), Qian's 2023 teaching seminar and her 2025 tribute talk for
   Shuki Bruck (no description to check), Winfree's other recorded talks (Mindscape covers more, by ear), Kwabena Boahen on
   The Future of Everything (2020, shorter and more general than Petrovici), a Sagence AI interview (overlaps Mythic), and
   two machine-made or news-digest episodes. No usable Soloveichik recording was found: the Foresight 2013 video and the UNM
   2013 colloquium files are gone (404), the Berkeley 2014 colloquium page has no recording, the ICML 2020 talk was given by
   Marko Vasić and repeats item 5.14, and UBC and BIRS recordings sit behind bot checks and were not opened.
7. **Listen-check**: Alex reports mispronounced names; fix in `engine/lexicon.tsv`, check `render_queue.py --dry-run`, and render:
   the hash covers the lexicon, so only the lessons whose spoken text changed re-render. 30 Nov 2026: first round of notes done
   (Caltech, read-out, CALCUL, reuse noun versus verb, logic gate names); 1.1, 2.7, 3.17, 5.6, 5.8, 5.10, 5.15, 6.2, 6.4 and 6.5
   re-rendered. Kokoro is deterministic, so unchanged sentences come out identical.
   30 Nov 2026, second round (audit of all 50 scripts, about 120 names and terms checked against Kokoro's phonemes): fixed
   Tianqi, Xianjin Xiao (Pinyin), Vasić, Vannevar, arXiv, bioRxiv, Arrhenius, Kirchhoff, Elowitz, exonuclease, ribosome,
   Bayesian, biotin and polymerase, each from the source named in lexicon.tsv; 18 lessons re-rendered.
   1 Dec 2026: Alex gave Adleman, Juris Hartmanis, Jehoshua, Srinivas, McMahon and Karishma Matange; 8 lessons re-rendered.
   Alex chose to leave the rest as Kokoro says them: Nuskell, Rothemund, Yurke, Genot, Rondelez, Ninio, Thubagere, Scalise,
   Majikes, Buterez, Zibo, Erlich. Karishma Matange (first author of BINND) is a woman; checked 1 Dec 2026 that no script,
   brief or syllabus entry gives her a wrong first name or pronoun.
   A spoken sample of the fixes is in project files, pronunciation/fixed-names-sample-2026-11-30.mp3.
   7 Dec 2026, from Alex's listening to 1.1 and 1.2: cascadable (first syllable as in cascade), copies and copied (KAH-peez,
   KAH-peed), asynchronous (AY-SING-kruh-nus) and separate, all from Merriam-Webster. "separate" is a heteronym: Kokoro always
   says the adjective (SEP-rit), so lexicon.tsv makes it the verb (SEP-uh-rate) only with a cue, the way reuse is handled: a
   word before it (to, can, we, that, which...), an object after it (the, them, two, a name's), or "separate timescales"
   after no determiner or number. Every script was checked: the verb rules hit 1.2 (twice), 1.14, 4.2, 4.5 and 5.1, and every
   other "separate" is the adjective. A new script that uses "separate" as a verb without one of those cues needs a new rule.
   25 episodes re-rendered (the words appear across all phases). Before-and-after sample in project files,
   pronunciation/fixed-words-sample-2026-12-07.mp3.
8. **Course improvements from the 1 December review**, which Alex approved on 4 December 2026.
   Thinking pauses: DONE 4 Dec. A `[think]` line in a script is 6.5 s of silence (about 7 s with the paragraph gap, under 6 s
   at 1.25x). Every lesson but 0.1 has one after its quick recall question and one after each closing question, each closing
   question now its own `[B]` paragraph. 0.1 explains the pauses, asks the listener to answer aloud, and to switch off any
   silence trimming in their podcast app. The hub's script view hides `[think]` lines.
   Fixes: DONE 4 Dec. 5.2's half-time rule (with both reactants at the same concentration, half-time = 1 / (rate constant x
   concentration): 10 s at 10 nM, about 17 minutes at 1 nM, as 6.1 says; the 0.69 form holds only with one reactant in large
   excess) and its brief; 5.10's bits figure (four to five bits, by 1.8's rule); "this year" and similar phrases in
   0.1, 2.7, 5.1, 5.17 and 5.56 now name the year.
   Phase reviews: DONE 4 Dec for all six phases (1.14, 2.21, 3.29, 4.21, 5.60, 6.9), about 1,350 to 2,000 words and 10 to 16 minutes each. One per phase, kind
   `review` (helper `review()` in `syllabus_data.py`), the last episode of its phase in the feed. Rules in `STYLE` under PHASE
   REVIEWS: every closing question that no later quick recall on the core path answers, minus any the next phase's first lesson
   asks, then two to four from earlier phases, then the phase goal; depth-lesson questions last, as optional; answers use only
   what the lessons say. 6.9 also closes the course: after the phase goal it asks for the six abilities from 0.1.
   Lead-in names: DONE 4 Dec. All 222 capitalised words in lead-ins that no lesson uses were checked against Kokoro's phonemes.
   Fixed from the sources named in `lexicon.tsv`: Gleick, ACS, Hjelmfelt, Courbariaux, Scellier, Aguirre, Pérez-Mercader,
   Noheda, Gaute (Einevoll) and BrainScaleS (9 lead-ins re-rendered; 2.19 has two of the names). Left as Kokoro says them for want of a source, unless Alex
   gives the pronunciation: Bengio, Ceze, Momeni, Ananthaswamy, Brihadiswaran, Angenent-Mari, Kempes.
   Re-render: DONE 4 Dec. All 50 lessons, the six reviews and the 9 lead-ins (65 episodes); feed 156 episodes, 586 min.
   Hub republished 4 Dec (113 files). One artifact publish takes at most 64 MB, so the files went in four publishes of under
   58 MB each: the page with every script and the first audio files, then the rest of the audio; files left out are kept.

## Obsidian notes (26 December 2026)

Alex keeps notes in an Obsidian vault meant for the whole PhD, with the course as one folder in it (Alex, 26 Dec).
`python3 engine/build_obsidian.py --vault "<vault folder>"` writes `DNA computing course/` (Course map, one note per phase,
one note per lesson, review, lab, podcast, video, audiobook and article, in phase folders) and `Papers/` (one note per paper,
named author and year, linked to the lessons it goes with), plus `Start here.md` and an empty `Ideas/` once. Each note has
an audio player for its episode, its links and NotebookLM prompt, and for lessons the three-sentence recap and closing
questions taken from the script. Rerun it after any syllabus or script change: it rewrites only the part between the
`%% course:start` and `%% course:end %%` markers and its own frontmatter keys, finds notes by their `course-id` property
wherever Alex has moved or renamed them, adds new items, and never deletes anything. `--dry-run` shows what would change.
The script uses only the standard library. The first build is in project files as `obsidian/PhD vault.zip`. Zotero stays
manual: Alex adds each paper by hand when downloading it for NotebookLM, so no Zotero import file is built.

## Rules

- Feed and hub order (`engine/listening.py`, `listening_order`), set 1 December 2026 at Alex's request so lead-ins sit beside their
  lessons: within each phase, lessons, labs and core items keep syllabus order. Each depth item that is not a lesson moves up to
  just after the block of the item named in its `pairs` (that lesson plus the core items after it, before the next core lesson).
  A depth item paired with a lesson in another phase stays at the end of its own phase, and depth lessons stay where the syllabus
  puts them, because their quick recall answers the lesson before them in syllabus order. A phase review always comes last in
  its phase, after any depth lessons, because it asks their questions too. Season = phase (phases 0 and 1 share
  season 1); episode number = listening position in the season; pubDates follow the same order. GUIDs never change, so a
  reorder never re-downloads anything. Since 4 December 2026 (Alex saw "Episode 7" titled "1.13" and read it as misnumbered),
  feed titles carry no syllabus id: the episode number is the only number in the title, and the notes open with
  "Syllabus item <id> (<track> <kind>)", the id the spoken audio and the hub use. The public page shows both.
  Since 16 December 2026 (Alex found the hub and the feed in different orders) the hub lists items in this same listening
  order, not syllabus order, and each row shows its podcast number (S1 E7) beside the syllabus id. Both builders take the
  order from `engine/listening.py`, so they cannot drift; change the order there only. `data/syllabus.json` and
  `briefs.md` keep syllabus order. A phase heading's goal and counts are unchanged.
- NotebookLM prompts (18 December 2026, Alex): each prompt is the background for its item's phase (`NLM_BACKGROUND` in
  `engine/syllabus_data.py`) followed by the item's focus, built once into `nlm.prompt`, which the hub's Copy prompt button
  and the feed notes both use. The background says what earlier phases covered and stops NotebookLM defining those terms
  (after Phase 1: gates, Turing machines, the von Neumann bottleneck; after Phase 2: Landauer's limit and the rest of the
  physics of computation; and so on), so it changes from phase to phase and stays fixed within one. Phases 0 and 1 keep the
  original "new to computer science" wording. Every background also says Alex knows classical supervised learning (random
  forests, boosting), as brief 3.1 assumes. When a phase's lessons change what they cover, update its background.
  Item 4.4 (Karpathy's recipe, an article heard as a Deep Dive) now has a prompt too, through `ext(..., nlm=(length, focus))`.
- Time estimates for NotebookLM items (18 December 2026, Alex): a Deep Dive at Default length is about 20 minutes and at
  Longer length about 60 (`NLM_MINS`); papers and 4.4 take their minutes from it, so hub totals follow. No character limit
  for the NotebookLM focus box is documented on Google's help page (checked 18 Dec); the longest prompt is about 1,030
  characters.
- Every external link must be verified before it goes in the syllabus; record how in the link's `check` field, and pass the
  check date as `on` (for example `"25 Nov"`) when it is not 16 November. `doi()` means the DOI came from PubMed; for a DOI
  opened directly, use `web("Publisher page (DOI)", url, "opened", date)`.
- Paper records and DOIs came from PubMed; keep DOI links when citing them.
- Commit messages end with the session attribution lines in use at the time.
