# tawjihlib DOX

## Purpose

- The Tawjih package: one chain of modules, each owning one part.

## Ownership

Modules in their chain order (`MODULES` in `__init__.py`):

| Module | Owns |
| --- | --- |
| `optimize` | Evaluation and candidate optimization engine (no dependencies). |
| `core` | Constants, the three-faced file model, examples, the `Store` (`new_node` may keep a given id; `id_taken`), identity (`who`), `PRIVATE_TAGS` and `is_private`. |
| `providers` | Model providers, `call_model`, retries and breakers, the policy, redaction, structured replies (`format`, `response_format`). |
| `tracing` | Traces of runs for Langfuse or OpenTelemetry. |
| `engine` | Running code faces (also sandboxed) and paths. |
| `commands` | Basic commands, path generation, the face editors, `stage_change`. |
| `library` | The library: `deposit` (Docling for PDF and Word when installed), `filter`, `accept`, source readers. |
| `manage` | Trees, history, state, sync, tags, audit. |
| `outputs` | Search (BM25 with Arabic evened, semantic, `--hybrid`), the index (with books; private files only to a local embedder), `check_embedder`, export, pack, ingest, stats, serve. |
| `evaluate` | Evaluations and the dataset compiler (`DATASET_SOURCES`: sources set by later modules, such as `cards`). |
| `governance` | Lock, review, stage, release, templates, doctor, schedules, provider settings and more. |
| `runtimes` | Where long jobs run. |
| `serving` | Model servers (vLLM, SGLang, Ollama ...). |
| `clusters` | Model servers on Kubernetes or through Ansible. |
| `arch` | The architecture lab. |
| `script` | Management statements (`do`), in English or Arabic. |
| `mcpserver` | Tawjih as an MCP server. |
| `home` | The home screen and `home TOPIC`. |
| `sysinfo` | What the machine says about itself (read only). |
| `monitor` | `tawjih top`. |
| `dashboard` | The board in a Tkinter window. |
| `health` | `tawjih health`. |
| `hwplan` | Placing work on hardware, measuring, reporting. |
| `hardware` | `tawjih hw`. |
| `router` | Choosing a provider per file (here or cloud); `PRIVATE_TAGS`, `provider_tier`. |
| `agents` | A bounded agent that proposes changes. |
| `optimizer` | Trying other wordings of instructions; staging the better one. |
| `tasks` | The project's tasks. |
| `research` | Looking things up outside this computer, with sources; the results list (`items`, `open`, `deep`, `bring`, `drop`, `note`); web engines (Wikipedia, SearXNG, Brave, Tavily, Exa), `search_chain` (within the policy's), `web_chain` (stop, next, local on a failure: titles, human and science faces, never the machine face or private files; `--merge`), `full_text` (by Tawjih, or r.jina.ai when asked); every result unverified. |
| `mcpclient` | Tawjih as an MCP client (`mcpc`). |
| `reports` | `tawjih report`. |
| `control` | `ctl` and `ps`. |
| `plus` | Agent Zero Lite +: memory (kept, merged), profiles, snapshots, injection framing, query (hybrid), standing rules, catch-up, cleanup, `about`. |
| `styles` | Answer styles (قوالب): the built-in ones (`solve`, حل مسألة, for a request that gives numbers and asks), and the project's own, `pick_style`, the reply schema per style, `collect` (sources and changes from the calls), `render` (text, md, json, Mermaid diagrams), `terminal` (Arabic for a terminal, optional python-bidi), `deep_research` (set into `research.DEEP`). |
| `saved` | Saved answers (محفوظات): each its own id and topic, apart from the files; `export` (Pandoc for docx, odt, pdf), `bring` into a face (staged), `link` into the tree with the same id (`Store.new_node(nid=)`); sets `research.KEEP`. |
| `study` | The study skills: analyze, laws, order, convert, examples, solve, expr; optional libraries through `lib()`. |
| `sci` | Where a request sits (محل الطلب): the registry (`sci_registry.json`: 9 sections, 56 disciplines, 492 branches and sub-branches `NN.NN.NN` under some, fixed numbers, links) and `check_registry`; the rules a person gave for a part (`sci_rules.json`: formula, conditions, uses; `load_rules` (kept until the file changes; callers never change it), `rules_of`, `rule_index`, `used_by` (a rule's `math_refs` read backwards), `check_rules` (refs must name a rule), `audit` (each discipline: branches with no rule or with a shared one, rules, computing, no link, linked disciplines, `math_suggestions` from `MATH_USES`; `calc audit [NN] [--math]`), `shared` (the parts a shared link joins: where a branch with no rule finds one), `graph_audit` (links, rules with none, `see_also` names that are not a rule with the nearest id; read by `sci registry --check`, never a problem), `sci rules PART`; always unverified; `calc` reads them for the assistant as data), `stages_of` (the request's form), `parts_of` (whole-word matching, Arabic evened), `locate` (the envelope), `stage_style`, the record (`sci/requests.jsonl`), the person's `fix` (`sci/corrections.json`); the request's elements: `check_elements` (kinds, needs, parts, links checked; every element unverified), `missing` (what the stage needs), `elements_block`; `SUGGEST` (a second opinion from later modules, kept as `model` in the envelope). No network, no model call of its own, nothing for the assistant to call. |
| `track` | The control and development layer (طبقة التحكم والتطوير), apart from the stages and working on them: per placed request `sci/track/RID.json` with each element's status, indicators (deviation by Tawjih), gates (no later-stage element goes active or done until the gate passes), changes (applied only when a person approves; a new version, the old in its history), improvements proposed by fixed rules (accepted as a new request linked to this one). `report` is written from the records; `reports_for` gives the assistant the reports a message names. Changed by a person only. |
| `cards` | Concept cards (بطاقات المفاهيم) in `sci/cards/ID.json`: six fields a card cannot lack (id, domain and discipline from its registry part, parent, definition, version) and the rest growing (laws with equations, assumptions, limitations with checkable conditions, alternatives, applications, references, prerequisites, worked cases); evidence levels raised only by rules (`check`: computed from worked cases with `study.evaluate`, never code; `set_evidence`: empirical and proven need a source and a person); `gaps`, `order` (prerequisites, no cycles), `from_element`, `cards_for` (the cards a message names, for the assistant), `fill` and `merge` (a style's parts written from a card's fields, `FILL`; what the model adds marked as its own); drafts from any text (`draft`: by the study rules, or `laws_by_model` in `windows`; staged in `stage/cards/drafts.json`; `take_draft` is a person's); `dataset_rows` (training pairs from checked claims only, set into `evaluate.DATASET_SOURCES`). Changed by a person only. |
| `weights` | The envelope's weighted input and output system (نظام الإدخال والإخراج في التغليف بالأوزان): a multinomial Naive Bayes model in the standard library with input heads (stage, discipline, branch, element kind and need) and an output head (style); `train` from the registry, labeled files, the person's confirmed requests, the styles they chose, and their cards (never what a model wrote); `sci/weights.json` (counts); `guess` and `element`; `evaluate` (rules, weights, both; baselines for elements); `export` with a model card (refuses weights that learned from the person's requests, cards or styles unless `--with-mine`; `train --public` leaves them out); a broken or foreign file gives no guess and never stops `locate`; only requests the person corrected are labels, not a correction carried to a like request; the discipline and branch heads use a uniform prior (a discipline with many words does not pull others), `FLOOR` 0.06 chosen on the tuned requests; adds `_suggest` to `sci.SUGGEST` (shown beside the rules' place, never in its stead). Training and exporting are a person's. |
| `calc` | The rules at work (القواعد في العمل): `match` = `evidence` (said, BM25, character trigrams, place) then `gated` (`GATE`, chosen by `bench/calc_match.py --tune` on the tune half of `tests/data/calc_requests.json`; a place alone is no rule; a rule's single words count only where the request sits; the index held by reference, never by `id`) ranked by RRF; `_placed` (the older match by place and phrases; a placed branch with no rule reads its shared parts' rules), `plan` (the order of work: data science's `PIPELINE`, then the registry's numbers), `brief`/`calc_block` (a rule for the assistant's prompt: data, unverified), `EXECUTORS` (Cochran, IQR, association, scaling, Pearson, Welch, OEE, Cpk, EOQ and ROP, KV cache, IRR: written anew in the standard library; a result is arithmetic, `"by": "tawjih (code)"`), `ALIASES` (another spec's id for a rule here), `run` and `chain` (`--then` passes `values`), `compute_all` (`plan --with`: each on its own); any rule's plain formula (`equations`: study's `to_python` on each side, with `NOT_ALGEBRA`, `MATRIX` and a name that came apart left out; `solve`: as written or numerically for the one missing name, `_roots` by sign changes and bisection; `check_conditions`: plain comparisons checked, a failed one refused; kelvin and `temperature` units; `e` a name unless raised to a power; `CONSTANTS` only named in a hint; with SymPy through `study.lib` (`_sympy_roots`: the formula rearranged, all real roots; not on fractional powers or long equations, where it can hang) and Pint (`si`: a value's unit into SI, refused in a rule with `OWN_UNITS`), the same numbers without them); a rule of any discipline is found when the request says two of its words of two words or more; a rule's `order` leads the plan. The request's own numbers: `solved` (the first rule it computes: `read_pairs` reads `NAME = number` and one list itself, `ask_inputs` asks a model for the rest, and `stated` keeps only a value the request gives, as written, as a percent, with an SI prefix, in bytes or bits, or in kelvin; `_quantity` reads a value with its unit; two reads at most; nothing guessed), `solved_block`, `computed_line`, `asks_number`. The rules the person linked: `related` (from `related_refs`, read both ways, and every other `*_refs` field; `KINDS` order (related, uses, related_by, used_by), then the earlier start rule, then how many link to it, then the request's words by BM25 and trigrams; `HOPS` and `RELATED_TOP` chosen by `bench/related_match.py --tune` on `tests/data/related_requests.json`; nothing for no rule), `related_computed` (a linked rule from what was given and computed, nothing guessed), `related_brief` (with conditions and pitfalls), `related_line`, `related_plan` (the order of work: first rule, disciplines reached, computed, what a linked rule still needs (`required`), one answer keeping every rule's caveats; written by Tawjih); `calc related`. A rule's notes in the request's language: `_field` (`f_en` for English). In `assistant.ALLOW` and every profile (`plus.READ`): it reads and computes, writes nothing (the person allowed it, 2026-12-18). |
| `assistant` | The assistant: `ALLOW`, `NEVER`, `RULES`, `check_args`, `run_tool`, the built-in loop (with compaction), the A0 Lite plugin. Before the model writes, `calc.solved` computes the request's own numbers (`extract`: the model that copies values, none when `ask` is given); the result goes to the prompt and Tawjih writes `computed_line` under the answer; `calc.related` gives the rules linked to the ones found, to the prompt as data with `related_plan`, under the answer as `related_line`, and in the record as `related` and `plan`; the prompt names the request's language. |
| `judge` | A measured judge (مُقيِّم مقاس): a model grades answers (`JUDGE_PROMPT` with a reference, a rubric without) or compares two (asked twice, the order swapped; a change of mind is "inconsistent", no verdict); with `--tawjih` the assistant answers each question in a fresh conversation and the judge grades it, one item after the other: a line per item (its number, the time, how long the answer and the grading took), and the run kept after each item; a failed call (the model busy, the network down) leaves that item without a verdict and the run goes on; `--resume` keeps what has a verdict and judges again what has an answer only (a run of the same name is refused without it); `label` (the person's verdicts, refused to the assistant); `measure`: agreement with the person's labels (accuracy, Wilson interval, Cohen's kappa, the table), position, length, the judge's own model apart, and trust only at kappa ≥ 0.6 on 30 labels; `show` as text, Markdown, JSON or one HTML page. Runs in `judge/NAME.json`; every verdict unverified, read by nothing else (not weights, cards or the dataset). |
| `cli` | The parser and `main()`. |

## Local Contracts

- **The chain.** A module imports only from the modules before it in
  `MODULES`, and only the standard library from outside. A late module
  (such as `study`) may be imported inside a function of an earlier
  one only if the test in `tests/test_v10.py` still passes; prefer moving
  the code.
- **Optional libraries** are reached through `importlib` (in `study`:
  `lib(name)` and `_imp(name)`), never with `import` at the top, and
  `TAWJIH_STUDY_OFF` or `tawjih.assist.json` `"study": {"off": [...]}` can
  turn each off. Models load from this computer only unless the policy
  allows the web.
- **`__all__`** lists what a module gives the package; `__init__` puts
  every name there into one namespace, so keep the list short and the names
  unique (`study` gives only `add_study_parser` and `cmd_study`).
- **The assistant** reaches the project only through `assistant.run_tool`:
  `check_args` first (allowlist, forbidden options, profile, private files),
  a snapshot before a change, output masked and framed. A new check goes
  there, not into a prompt.
- Every model call goes through `providers.call_model`.
- **Evidence** is raised only by `cards` rules: a model's claim stays
  unverified, `computed` comes only from worked cases, `empirical` and
  `proven` only from a person with a source.
- **The control layer** is a person's: `track` refuses changes under
  `TAWJIH_ASSISTANT`, and its report is never the model's text.
- **The weights** learn only from what a person or the registry gave:
  never from elements or places a model wrote. They suggest; the place an
  answer uses is the rules' or the person's.
- **The judge** is measured, not trusted: its verdicts are unverified
  and feed nothing; the person's labels decide whether it may be leaned on.
- **The registry** is data (`sci_registry.json`), edited by a person. A
  number is never reused; `tawjih sci registry --check` must pass. Words
  are added as keywords of a part, not as code.

## Work Guidance

- A new module: add it to `MODULES` at the right place, give it a
  docstring, a header and `__all__`, and a row in the table above.
- Keep functions testable without a model: take `ask` or use the `fake`
  backend in tests.

## Verification

- `python -m unittest discover -s tests` (in `tawjih-ai-0.04.0/`), with
  `tests/test_v10.py` (the chain) and `tests/test_dox.py` (this table).

## Child DOX Index

No child DOX files.
