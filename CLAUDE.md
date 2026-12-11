# Setlist — revision app: content pipeline guide

Public repository, served by GitHub Pages at https://shophierro-code.github.io/revisions/
(deploys automatically about one minute after a push to `main`).

**Never commit personal data here**: no names, school, grades, e-mail addresses, the student's
answers, bilans or any analysis of them. Only app code and lesson content belong in this repo.
The report recipients come from the private setup link (`?c=` parameter, stored on the phone),
never from the code.

This repository also hosts a second, separate app: **Kick-off**, a beginner English course in `kickoff/`
(https://shophierro-code.github.io/revisions/kickoff/). Its format and rules are in `kickoff/CLAUDE.md`;
everything below is about Setlist only.

## Files

- `index.html` — the whole app (vanilla JS, no build step). Progress lives in the phone's
  `localStorage`; nothing is sent anywhere except the e-mail report the student sends herself.
- `content/index.json` — the published sessions, with a short summary of each block.
  **Bump `v`** (e.g. `"2026-12-14.1"`) on every content change: it busts the caches.
- `content/sessions/sNN.json` — one file per session: **2 blocks of about 25 min**. The app
  appends a 10-minute spaced-repetition "encore" automatically (block `cards` + Arabic deck).
- `content/arabic.json` — Arabic vocabulary deck, 4 new words per session.
- `content/lexicon.json` — `{v, words: {key: {en, fr, x, e?}}}`: explanations for words of the texts
  that are neither flashcards nor glossary words. When the student taps such a word, the app shows
  it from here; if it is missing, the word waits in her lexicon until you add it (see below).
- `tools/validate.py <repo>` — structural checks (run before every push).
- `tools/e2e.py W H N` — headless end-to-end run of N sessions, lexicon included (needs
  `python3 -m http.server 8765` in the repo root and Chrome at `/usr/bin/google-chrome`). `FR=1` also opens
  the French help on every answered screen. The `scroll` list must stay empty.
- `tools/decode_bilan.py` — decodes the data code of an e-mail report.

## Session file

```json
{"id": "s05", "n": 5, "blocks": [BLOCK, BLOCK]}
```

BLOCK: `id` (`<subj>-NN`, e.g. `bio-02`), `subject` (english | biology | chemistry | physics |
maths | business | psychology), `title` (EN), `titleFr`, `minutes` (25), `goalsFr` (3 short goals),
optional `text` `{title, body, gloss: [GLOSS, …]}` (paragraphs separated by `\n`), `steps`, `cards`.

`cards`: 6–7 flashcards `{id: "<blockId>:kN", f: English term, b: short French meaning,
x: French explanation (1–2 sentences: meaning, nuance, usage, false friend if any), e: English example
(ideally the sentence from the lesson or text)}`. Every card goes into the student's lexicon.

GLOSS (8–10 per text, the words most likely to block her): `{w: word as written in the text, fr: short
French meaning, x: French explanation}`, or `{w, fr, k: "<card id>"}` when a flashcard already explains
the word (no duplicate entry). The example sentence is taken from the text automatically.

## Step types (every step has a unique `id`)

All question types (`mcq`, `tf`, `input`, `match`, `order`) accept `lex: [ids]`: lexicon entries (card ids or
`w:<gloss word in lower case>`) marked « À revoir » when she answers wrong. Put it on every vocabulary question.

| type | fields |
|---|---|
| `card` | `title`, `titleFr`, `en`, `fr` (both full, `**bold**` and `\n` allowed), optional `points` + `pointsFr` (same length; prefix `+ ` / `- ` for pros/cons), `keywords` [[en, fr]], `figure` |
| `read` | shows the block `text` |
| `mcq` | `q`, `qFr`, `options` (≤4), `answer` (index), `explain`, `explainFr`, optional `quote`, `ref: "text"`, `keep: true` (no shuffle) |
| `tf` | `q`, `qFr`, `answer` (true/false), `explain`, `explainFr` |
| `input` | `q`, `qFr`, `answers` (accepted, compared case/space/accent-insensitive), optional `numeric: true` |
| `match` | `q`, `qFr`, `pairs` (≤4, right side unique), `explain`, `explainFr` |
| `order` | `q`, `qFr`, `items` in the CORRECT order (≤5), `explain`, `explainFr` |
| `write` | `q`, `qFr`, `hint`, `minWords`, `model`, `modelFr`, `checks` (3–4 self-check lines, in French) |

Figures available: `alveolus`, `airway`, `ptable`, `atomsize`, `liability`, `pee` (the P–E–E–L paragraph), `breathing` (breathing rate: rest, exercise, recovery), `ionic` (dot-and-cross NaCl), `symbols` (8 circuit symbols), `meters` (ammeter in series, voltmeter across a lamp). Add new SVGs to `FIG` in `index.html`.

## Pedagogy rules

- Level: IGCSE (9–1), Year 10, **English as a First Language** for English. Use exam command
  words (state, describe, explain, analyse) and marks.
- The student is 14: motivating but never childish (no baby talk, no cute mascots).
- English first. French is only a safety net, shown when she taps FR: card `fr`, keyword
  translations and the reading glossary stay hidden until asked, and every FR tap is counted
  in the report.
- Exercises test her comprehension of English: questions are shown in English only and `qFr`
  appears only after she has answered (with `explainFr`). Write questions she can answer only
  if she understood the English (meaning of words, ideas from the cards and texts).

### English level (important)

- She speaks English **very well but is not a native speaker**. Never simplify the English:
  texts, cards and explanations use natural, precise English at IGCSE First Language level
  (textbook register in science, business and maths). Full French versions are still required
  (`fr`, `qFr`, `explainFr`, `modelFr`).
- Comprehension must be **demanding**. No retrieval questions answered by spotting a word
  (who? which number?), no obvious answers, no silly distractors. Test what a fluent
  non-native reader can miss: connotations of near-synonyms, figurative meaning, idioms and
  phrasal verbs, register, irony and tone, implicit feelings and motives, the writer's purpose,
  French false friends (pretend, tentative, eventually, actually…). Distractors must be
  plausible misreadings (too literal, over-read, wrong person, wrong part of the text).
- English extracts: original literary prose with rich vocabulary (never copy published texts),
  ≤ ~170 words, 8–10 glossed words. Quotations inside questions stay short (≤ ~20 words) and
  text-based questions carry `ref: "text"` (a “Revoir le texte” button in the header).
- Flashcards: words or terms she probably does not know yet (advanced vocabulary from the
  extract, analysis terminology, false friends), never basic words.
- Science, business, maths: application to unfamiliar contexts, scenarios, data and “which
  statement is correct” items rather than one-word recall; the science stays IGCSE level.
- If the reports show high scores with little FR use, raise the difficulty further; if scores
  drop, add scaffolding (examples, hints), but never simplify the English itself.

### Lexicon (onglet « Lexique »)

- Her lexicon grows by itself: the flashcards and glossary words of every finished track, plus any
  word she taps in a text. A word becomes « À revoir » when she looks it up, answers a linked question
  wrong (`lex`) or fails it in a review; it then comes back in the reviews until she knows it.
- Each entry shows the French meaning, the French explanation `x` and the English example `e`, so every
  card and glossary word needs a real explanation, written for a 14-year-old French speaker.
- Words she tapped that the app could not explain arrive in the report (`state.ask`): add each one to
  `content/lexicon.json` with the meaning that fits its sentence, then bump `v` in `content/index.json`.

### Format

- One block ≈ 25 min: 3–5 cards, 7–10 auto-marked items, 1 short written task.
- **Every screen must fit a phone without scrolling**: card ≤ ~70 words including points,
  ≤ 4 points, ≤ 4 options of ≤ ~14 words, explanations ≤ ~35 words (French included),
  extracts ≤ ~170 words. Check with `tools/e2e.py` at `375 667` and `375 548`.
- Accuracy first: re-check every fact, number and `answer` index before pushing.
- Never reuse an id that already exists (blocks, steps, cards).

## Publishing new sessions

1. Write `content/sessions/sNN.json`. 2. Add it to `content/index.json` (block summaries: `id`,
`subj`, `title`, short `titleFr`, `min`) and bump `v`. 3. `python3 tools/validate.py .`
4. Commit (e.g. "Séances 5 à 8") and push to `main`.

## Report data (decoded)

`{sid, n, started, finished, blocks: {<blockId>: {t: seconds, res: {stepId: {ok, a}}, w: {stepId:
{text, checks, words}}, flags: [card ids marked "pas compris"], fr: FR-button uses, xp}, "rev-sNN":
{items: [[cardId, ok]]}}, state: {xp, streak, deck: {cardId: [box, due, n, ok]}, cards, arIdx, done,
lex: {entryId: [status, lookups, errors, dateAdded]}, ask: [[word, sentence, source, subject]], lexViews}}`
(lexicon status: `n` new, `h` à revoir, `o` acquis, `p` asked, explanation still missing).
