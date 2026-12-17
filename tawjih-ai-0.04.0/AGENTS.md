# Tawjih 0.04.0 DOX

## Purpose

- The current Tawjih (توجيه): the command line, the three-faced files, the
  library, the paths, and the assistant (`tawjih assist`).

## Ownership

- `tawjih.py` is the entry point (it calls `tawjihlib.cli.main`).
- `tawjihlib/` is the package. See its own `AGENTS.md`.
- `tests/` holds the tests. See its own `AGENTS.md`.
- `plugins/` holds optional plugins that are loaded by name
  (`neural_bridge.py`, `hw_orchestrator.py`).
- `linux/` holds the four-window desk for Linux (GTK and Tkinter).
- `docs/` holds guides (`study.md`), the knowledge engine's goals and
  where they stand (`knowledge-engine.md`: change a goal's state when its
  work is merged), the paper on the envelope's weights
  (`weights-paper.md`, `weights-paper_ar.md`: its numbers come from
  `../bench/weights_cv.py`; rerun it and update both when they change),
  and PyPI and screenshot notes.
- `SPEC.md` is the specification. `paper.md` and `paper.bib` are the paper.
- `README.md` and `readme_ar.md` are the same text in English and Arabic.

## Local Contracts

- A file is a folder `files/ID/` with `head.json` and three faces: human,
  machine (instructions, code, examples) and science (the reading side).
  The faces share one id, number and title.
- Running a path uses only the machine face. The human and science faces are
  never sent to a model by a run.
- A file tagged private (`core.PRIVATE_TAGS`, `core.is_private`) is never
  sent off this computer: not to a model, and not to an embedder (`index`
  leaves it out when the embedder is elsewhere). The policy
  (`tawjih.policy.json`) can only restrict, and its `allow_network` applies
  to embedders (`outputs.check_embedder`) as to models.
- Every model call goes through `providers.call_model`: policy, redaction,
  retries, fallback, usage records, and a JSON schema when one is wanted.
- Where a request sits (`sci`) is a suggestion the person corrects. It
  never widens what the assistant may do, and the person's style choice
  always comes before the stage's.
- The control and development layer (`track`) is independent of the
  stages and works on them. A person changes it; the assistant only reads
  its report, which Tawjih writes from the records.
- A judge's verdict (`judge`) is a model's: unverified, never a label,
  evidence or dataset row. The person's labels measure the judge.
- A concept card's evidence is raised only by rules (`cards`): never by a
  model, `computed` only from worked cases, `empirical` and `proven` only
  from a person with a source.

## Work Guidance

- A new command gets a parser in its module (`add_*_parser`, registered in
  `cli.py`), a line in `README.md` and `readme_ar.md`, and tests. If the
  assistant may use it, it also gets an entry in `assistant.ALLOW` and in
  the profiles (`plus.PROFILES`), and an example in `assistant.RULES`.
- After changing commands, run `python ../scripts/make_commands.py`.
- Text from outside (web, MCP, books, papers) that reaches the assistant
  goes through `plus.frame_external` (add the command to `plus.EXTERNAL`).

## Verification

- `python -m unittest discover -s tests` from this folder.
- `python -m pyflakes tawjihlib/*.py` (if installed) shows nothing.

## Child DOX Index

| Child | Scope |
| --- | --- |
| [tawjihlib/AGENTS.md](tawjihlib/AGENTS.md) | The module chain and what each module owns. |
| [tests/AGENTS.md](tests/AGENTS.md) | How the tests are built and run. |
