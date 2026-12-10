# Kick-off — beginner English app: content pipeline guide

Second app of this repository, served by GitHub Pages at https://shophierro-code.github.io/revisions/kickoff/
(deploys about one minute after a push to `main`). The rules of the root `CLAUDE.md` apply: **never commit
personal data** (no names, school, assessments, e-mail addresses, answers, reports or any analysis of them).
The learner-specific context lives in the private scheduled task, never in this repository.

Learner (generic): a 10-year-old **beginner** in English (EAL, early acquisition) at a British primary school
(Year 6), French as home language, loves football. One session = **30 min a day**: warm-up (12 min, sounds and
words) + main drill (12 min: read and write, or listen and speak) + cool-down (6 min, automatic spaced review of
the words). The school's own phonics app stays on top of this; Kick-off complements it.

## Files

- `kickoff/index.html` — the whole app (vanilla JS, no build step). Progress lives in `localStorage`
  (`kickoff.v1`); nothing is sent anywhere except the e-mail report. Text-to-speech uses the phone's English
  voice; voice recordings stay on the phone (never sent).
- `kickoff/content/index.json` — published sessions: `{v, updated, sessions: [{id: "kNN", n, file, parts:
  [{id, kind, title, titleFr, min, skills}]}]}`. **Bump `v`** on every content change.
- `kickoff/content/sessions/kNN.json` — one file per session, 2 parts.
- `kickoff/content/lexicon.json` — `{v, words: {key: {en, fr, x, e, pic?}}}`: words of the stories that are
  neither part words nor glossary words (key = the word in lower case, as written: `"o'clock"`). Words the
  learner tapped and the app could not explain arrive in the report (`state.ask`): add each one here with the
  meaning that fits its sentence, then bump `v` in `index.json`.
- `tools/validate_kickoff.py .` — structural checks (run before every push).
- `tools/e2e_kickoff.py W H N` — headless run of N sessions (needs `python3 -m http.server 8765` in the repo
  root). `FR=1` also opens the French help, `FAKEMIC=0` tests the no-microphone path. The `scroll` list must stay
  empty; `small` lists screens scaled below 0.85 (keep it short). Check `375 667` and `375 548`.
- `tools/decode_bilan.py` — decodes the `KICKOFF-DATA` code of a report.

## Session file

```json
{"id": "k05", "n": 5, "parts": [PART, PART]}
```

PART: `id` (`snd-NN` sounds, `rw-NN` read & write, `spk-NN` listen & speak, `sci-NN` / `mat-NN` / `geo-NN`
curriculum words), `kind` (`warmup` | `main`), `title` (EN), `titleFr`, `minutes` (12), `skills` (2 of `LIS`,
`SPE`, `REA`, `WRI`), `goals` (3 short English goals) + `goalsFr`, `words`, optional `text`, optional `audio`,
`steps`.

- `words`: the new words of the part (≤ 6, they go to the deck and the lexicon):
  `{id: "<partId>:wN", en, pic (one common emoji), fr, x (French explanation for a 10-year-old: pronunciation
  tip, spelling, false friend), e (English example, ideally from the part)}`.
- `text`: `{title, pic, body (≤ ~110 words, lines separated by \n), gloss: [{w, fr, x} | {w, fr, k: "<word id>"}]}`
  (6–9 glossary words, the ones most likely to block him).
- `audio`: `{title, pic, script}` (≤ ~70 words, read aloud by the phone's voice; short clear sentences).

## Step types (every step has a unique `id`)

Question types accept `lex: [ids]` (word ids or `w:<gloss word in lower case>`), marked « to review » when
answered wrong, and `skill` to override the default skill. Default skills: listen/follow → LIS, say → SPE,
mcq/match/sort → REA, spell/build/write → WRI (grammar mcq → set `"skill": "WRI"`; questions on the audio → `LIS`).

| type | fields |
|---|---|
| `card` | `title`, `titleFr`, `en`, `fr` (`**bold**`, `\n`), optional `ex` (≤ 4 example lines, each playable), `pic` |
| `words` | `ids` (part words, ≤ 6), optional `q`/`qFr` — tap a picture to hear it |
| `listen` | `say` (spoken by the phone), `options` (≤ 4, strings or `{t, pic}`), `answer`, `explain`, `explainFr`, optional `q`/`qFr`, `keep` |
| `mcq` | `q`, `qFr`, `options`, `answer`, `explain`, `explainFr`, optional `sentence` (with `___`), `pic`, `ref: "text"` / `"audio"`, `keep` |
| `spell` | `say`, `answers`, `pic`, `hint` (`_ _ o p`), `explain`, `explainFr` |
| `build` | `words` (tokens in the correct order, punctuation as its own token), optional `extra` (distractors), `explain`, `explainFr` |
| `follow` | `say` (2–3 step instruction) or `ref: "audio"`, `items` (≤ 6 `{t, pic}`), `order` (indices), `explain`, `explainFr` |
| `sort` | `q`, `qFr`, `buckets` (2–3 labels), `items` (4–8 `{t, pic, b}`), `explain`, `explainFr` (each item is read aloud) |
| `match` | `pairs` (≤ 4, right side unique), optional `q`/`qFr`, `explain`, `explainFr` |
| `read` | shows the part `text` (Read to me, Hard words, tap a word) |
| `audio` | plays the part `audio` (Show the words is counted as help) |
| `say` | `model` (+ `modelFr`) and/or `stems`, optional `q`/`qFr`, `pic` — record, listen back, self-rate |
| `write` | `q`, `qFr`, `stems` (each ends with `…`), `sentences` (target), `minWords`, `model`, `modelFr`, `checks`, `checksFr`, optional `pic` — the app also checks capitals, end marks and « i » |

## Pedagogy rules

- **English first**, with very simple and consistent instructions (reuse the same phrasing), always playable.
  French is the safety net: the FR button (every tap is counted in the report). Questions about a text or an
  audio (`ref`) show their French only after he has answered, so they test his English.
- One part ≈ 12 min: 1 card, 1 words step, 6–9 auto-marked items, 1 production (`say` or `write`).
- Follow a clear progression: phonics (digraphs, long vowels, -ed, -ing, contractions, prefixes un-/re-…),
  grammar (am/is/are, can, past -ed, present -ing, questions, capitals and punctuation), vocabulary themes,
  listening (instructions, then main idea + 2 details), reading (literal, then « I think… because… »), writing
  (4–5 sentences with stems and a checklist), speaking (sentence stems, record and play back).
- Pre-teach Year 6 curriculum words (science, maths, geography) with pictures.
- Distractors are plausible for a beginner (minimal pairs ship/sheep, can/can't, rain/ran; typical French-speaker
  errors: « I have ten years », « he cans », lower-case days and « i »). No trick questions.
- Contexts: football, school, family, food, the UAE; never childish baby talk, but playful is fine at 10.
- Adapt from the reports: below 60 % in a skill or a point → teach it again differently, with more support
  (more listening, pictures, shorter items, a worked example); above 85 % with little FR → move on (longer
  texts and audio, inference, more free writing, less scaffolding). Reuse the « to review » words in new texts.
- **Every screen must fit a phone without scrolling** (check with the e2e script at `375 667` and `375 548`):
  options ≤ ~12 words, explanations ≤ ~25 words, texts ≤ ~110 words.
- Accuracy first: re-check every answer index, spelling and fact. Never reuse an id (parts, steps, words).

## Report data (decoded)

`{v, app, cv, sid, n, name, started, finished, parts: {<partId>: {t: seconds, res: {stepId: {ok, a, sk, k?, n?}},
w: {stepId: {text, words, auto: {n, cap, end, iLow, target}, checks}}, sp: {stepId: {rec, self, fb, skip?}},
flags: [card ids marked "Not clear"], fr: FR uses, tx: audio transcript views, plays?, done, sk0}, "cool-kNN":
{items: [[wordId, ok, mode]]}}, state: {sk: skill points, ratings: {LIS, SPE, REA, WRI}, streak, deck: {wordId:
[box, due, n, ok]}, done, lex: {entryId: [status, lookups, errors, dateAdded]}, ask: [[word, sentence, source]],
lexViews, perfect}}` (lexicon status: `n` new, `h` to review, `o` known, `p` asked, explanation missing; review
mode 0 = hear → picture, 1 = picture → word, 2 = word → French meaning).

## Publishing new sessions

1. Write `kickoff/content/sessions/kNN.json`. 2. Add it to `kickoff/content/index.json` (parts summary) and
bump `v`. 3. `python3 tools/validate_kickoff.py .` 4. e2e at both sizes. 5. Commit (e.g. « Kick-off : séances 5
à 8 ») and push to `main`.
