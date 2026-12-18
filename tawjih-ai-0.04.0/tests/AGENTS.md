# Tests DOX

## Purpose

- Tawjih's tests, run with the standard library's `unittest`.

## Ownership

- `test_tawjih.py` owns `Base`: a project in a temporary folder, `cli(...)`
  to run a command and catch its output and exit code, `fill(ref, ...)` to
  set faces, and the `fake` model backend (`self.replies`, `self.prompts`).
- `test_plus.py` owns `Plus` (adds `tool(...)`, a call as the assistant
  makes it, with a profile). Most assistant tests build on it.
- `test_study.py`, `test_rules.py` and `test_skills.py` cover the study
  skills, standing rules, and reading, search and reasoning.
- `test_v10.py` checks the module chain. `test_dox.py` checks the DOX.
- `test_styles.py` covers the answer styles; `test_research_list.py` the
  results list of external research and its tools; `test_saved.py` saved
  answers (their own id, bring, link, export).
- `test_sci.py` covers where a request sits: the registry, the stage, the
  parts (with the cases a letter-matching wrapper got wrong), the style
  for the stage, corrections, the request's elements (checked, never
  trusted), the assistant's use of it, sub-branches and their rules (`TestSubBranches`), `math_refs` both ways (`TestMathRefs`), and `scripts/import_domain.py` (`TestImportDomain`: a spec is read, never run). It measures
  against `data/sci_requests.json` (used to tune the registry's words) and
  `data/sci_requests_unseen.json` (not used for tuning; keep it so). Its
  floors keep the measures from going back.
- `test_track.py` covers the control and development layer: the record
  made from a placed request, status, gates holding later stages,
  indicators, changes and versions, proposed improvements, that only a
  person changes it, and the report the assistant reads.
- `test_cards.py` covers concept cards: the fields a card cannot lack,
  worked cases (agreeing, built to break a limit, disagreeing), the
  evidence rules, gaps, prerequisites in order, that only a person changes
  them, the assistant reading the cards a message names, and a style's
  parts written from a card (the model's additions kept apart), drafts
  from any text (staged, by rules or a model in windows), and training
  pairs from checked claims only.
- `test_search.py` covers web search across engines: Exa, the chain and
  the policy's, stop, next and local on a failure, merged results, full
  text (and Jina only when asked), every result unverified.
- `test_weights.py` covers the envelope's weights: trained from the
  registry, labeled files, the person's corrections and cards, never from
  what a model wrote; the same examples give the same file; measured on
  `data/sci_requests_unseen.json` and `data/sci_elements_unseen.json` (not
  used in training; keep them so) against the rules and a baseline; shown
  beside the rules' place; a person's to train and export.
- `test_judge.py` covers the measured judge: items, the order swapped,
  agreement and kappa against the person's labels, trust only with enough
  labels, its own answers and length apart, Tawjih's assistant answering
  and being graded, the person's labels (refused to the assistant), the
  report (text, Arabic, HTML), and that its verdicts feed nothing.
- `test_calc.py` covers the rules at work: each calculation checked by
  hand (the production ones too: OEE, Cpk, EOQ and ROP, KV cache), the
  other spec's ids as aliases, any rule's formula read and solved (each
  answer by hand), what is not algebra left unread, conditions and kelvin
  refused, every formula run without a crash, SymPy and Pint run with
  and without them (`TestWithLibraries`), `plan --with`, a common word kept from the
  registry, its inputs refused when wrong, a step's values passed on, a
  request finding its rules and their order (word order, pronouns,
  typos; a place alone is no rule; floors on the held-out half of
  `data/calc_requests.json`: never tune on it), the rules reaching the
  assistant as data, the assistant computing by `calc` (and its wrong
  actions and options refused), and the request's own numbers
  (`TestFromTheRequest`: read by Tawjih or a fake reader, a value the
  request does not state dropped, units, the worked-problem style, the
  line Tawjih writes and the language named in the prompt).
- `test_launcher.py` runs the root launcher: `--tawjih VERSION` before
  the command picks a kept Tawjih, `--tawjih` after it reaches the command.
- `test_privacy.py` checks that private files and the policy hold for
  embedders.
- The other files cover one area each, named after it.

## Local Contracts

- No test reaches the network or a real model. Use the `fake` backend, an
  `ask=` function, or `unittest.mock.patch` on `providers._post`,
  `outputs.EMBEDDERS` or a module function.
- A test of an optional library runs twice where it matters: with it, and
  with `TAWJIH_STUDY_OFF` turning it off. A test that needs the library
  itself uses `skipUnless`.
- Tests never write outside their temporary folder. The identity is
  redirected through `TAWJIH_IDENTITY`.
- The assistant's limits are tested as refusals (exit code 2), not by
  reading prompts.

## Work Guidance

- A new command or check gets a test of what it does and of what it
  refuses.
- Keep fixtures small and in the test file (see `PAPER_AR` in
  `test_study.py`). Labeled sets for measuring go in `data/`.

## Verification

- `python -m unittest discover -s tests` from `tawjih-ai-0.04.0/`, all
  passing (some skipped where a library is missing).

## Child DOX Index

No child DOX files.
