# Scripts DOX

## Purpose

- Scripts that write files of this repository from the program itself, so
  the files cannot drift from it.

## Ownership

- `make_commands.py` writes `COMMANDS.md` from Tawjih's parser, the
  assistant's allowlist and profiles, the statement and path tables of the
  README, and A0 Lite's `help` (Python 3.12+).
- `import_domain.py` adds a person's domain spec (a Python dict of
  subdomains and rules, read with `ast`, never run) as sub-branches
  `NN.NN.NN` of a branch of `sci_registry.json`, with their rules in
  `sci_rules.json`. A file of several domains (`--into NN`) sends each to
  the branch of its name (or of `--map KEY=NN.NN`; `--name VAR` picks one dict of a file that has several), its rules on the branch itself, with `math_refs`
  (rule ids it uses) kept. Words that name more than one thing (`AMBIGUOUS`) or
  already point elsewhere are listed, not added. Running it twice changes
  nothing. A file of rules keyed by id (`rule_id`, `ai_action_guide`,
  `pitfalls`, `alternatives`, `inputs_schema`, `keywords`) adds these
  to rules already there (`guide`, `pitfalls`, `alternatives`,
  `inputs`, `keywords`; `action_guide` and `stage`, as `guide` and
  `order`), for `calc`; an id in `calc.ALIASES` enriches the rule it
  names. A file of rules keyed by id that each name a `subtopic_ar`
  places them: on the branch of that name, the one `--map RULE=NN.NN`
  names, or a new branch or sub-branch (`--sub RULE=NN` or `NN.NN`,
  named after the subtopic); `--create "AR|EN|SECTION"` makes `--into NN`
  a new discipline whose subtopics are its branches. Each language keeps
  its own field (`guide` / `guide_en`, ...); `cross_refs` that are rules
  here become `related_refs` (checked), the others `see_also`, which
  moves to `related_refs` once a later file brings that rule, or when `calc.ALIASES` names the rule it means (`--links` does only that, importing nothing). A rule's `math_refs` stays its own field and its `source` (who wrote it, when not the person) is kept. `--share NN.NN=NN.NN` only adds a shared link between two parts. `--math` only adds to each rule's `math_refs` what `sci.math_suggestions` finds its formula uses (the person agreed, 2026-12-19).
- `rule_drafts/`: rule files drafted by Claude for what `calc audit` and `bench/core_laws.py` found missing, in the person's format, imported with `import_domain.py`; each rule carries `source` and stays unverified. An id
  already in the rules file is replaced and moves to the new place, so a
  file that reuses an id for another rule is renamed or trimmed first.

## Local Contracts

- A generated file is never edited by hand. Change its source, then run
  the script.
- A script reads the current Tawjih from `VERSIONS.json`, not a fixed path.

## Work Guidance

- After any change to commands, options, `ALLOW` or the profiles:
  `python scripts/make_commands.py`.
- After `import_domain.py`: `tawjih sci registry --check`, then
  `python bench/weights_cv.py` and the README's weights table.

## Verification

- `python scripts/make_commands.py --check` exits 0.

## Child DOX Index

No child DOX files.
