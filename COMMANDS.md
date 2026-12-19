# Commands of Tawjih AI · أوامر توجيه الذكي

Every command in one place: Tawjih's command line, its statement language (`do`) and path language, the assistant's one tool, and Agent Zero Lite's own commands. Made by `scripts/make_commands.py` from the programs themselves (Tawjih AI 0.04.0, Agent Zero Lite 0.12.0); do not edit it by hand.

كل الأوامر في مكان واحد: سطر أوامر توجيه، ولغة العبارات (`do`) ولغة المسارات، وأداة المساعد الوحيدة، وأوامر Agent Zero Lite نفسها. يُولَّد هذا الملف من البرامج نفسها بـ`scripts/make_commands.py`، فلا تعدّله يدوياً.

- [0. How to use · طريقة الاستعمال](#0-how-to-use)
- [1. Tawjih's command line · سطر أوامر توجيه](#1-tawjihs-command-line)
- [1b. Each command: how to write it · كيف يُكتب كل أمر](#1b-each-command-how-to-write-it)
- [2. Statements: `do` · لغة العبارات](#2-statements-do)
- [3. The path language · لغة المسارات](#3-the-path-language)
- [4. The assistant's tool · أداة المساعد](#4-the-assistants-tool)
- [5. Agent Zero Lite's commands · أوامر Agent Zero Lite](#5-agent-zero-lites-commands)
- [6. Names both have · الأسماء المشتركة](#6-names-both-have)

## 0. How to use

### بالعربية

**مرة واحدة:** نزّل المستودع، وأنشئ مشروعاً، واربط نموذجاً (مثلاً Ollama على جهازك):

```
git clone https://github.com/AlmodinyMk/tawjih-ai
mkdir كتبي && cd كتبي
python ../tawjih-ai/tawjih-ai.py init
python ../tawjih-ai/tawjih-ai.py provider add local --kind ollama --model qwen3:8b
python ../tawjih-ai/tawjih-ai.py provider default local
python ../tawjih-ai/tawjih-ai.py index --model bge-m3      # للبحث بالمعنى (اختياري)
```

اختصار (لينكس وماك) في `~/.bashrc`، فتكتب `tawjih` بدل المسار كاملاً:

```
alias tawjih="python ~/tawjih-ai/tawjih-ai.py"
```

وعلى ويندوز استعمل `tawjih-ai.cmd` من المجلد، أو أضف المجلد إلى PATH.

**كل يوم:**

| تريد | اكتب |
|---|---|
| محادثة مع المساعد | `tawjih` |
| رسالة واحدة | `tawjih "رتّب فصول الفرع 2"` |
| مساعداً يقرأ فقط | `tawjih --profile reader` |
| مساعد توجيه المدمج بدل A0 Lite | `tawjih --builtin` |
| ما جهّزه المساعد، ثم تطبيقه | `tawjih stage --show` ثم `tawjih stage --apply 1.2` |
| أي أمر من القسم 1 | `tawjih tree`، `tawjih task list` ... |
| أمراً من أوامر A0 Lite (القسم 5) | `tawjih a0 goal "..."` |
| الرجوع عن تغيير أجراه المساعد | `tawjih release list` ثم `tawjih release rollback الاسم --yes` |
| السماح بالبحث في الإنترنت وMCP | `tawjih policy set --allow-web true --yes` و`--allow-mcp true --yes` |
| قاعدة دائمة للمساعد | `tawjih rules add "اكتب بالفصحى"`، وما يقترحه المساعد: `tawjih rules pending` |
| إجابة بقالب | «… على شكل ملاحظة» في الرسالة، أو `tawjih assist --style research`، والقوالب: `tawjih styles` |
| حفظ الإجابات | `tawjih assist --keep` أو `/keep` في المحادثة، ثم `tawjih saved` |
| محفوظة إلى وجه أو إلى الشجرة | `tawjih saved bring e1d13b --to 1.2 --side science` أو `tawjih saved link e1d13b --parent 1.1` |
| ملف Word أو PDF من محفوظة | `tawjih saved export e1d13b answer.docx` (يحتاج Pandoc) |
| دراسة بحث | `tawjih study analyze 1.2` ثم `study laws` و`study order` و`study examples --verify` |
| استدلال من القوانين | `tawjih study solve --for Wk --given m=2 a=3 d=4` |
| البحث بالمعنى والكلمات | `tawjih search "سؤال" --hybrid` (بعد `index --model bge-m3`) |
| بحث في الإنترنت، وقائمته | `tawjih research web "موضوع"` ثم `research items` و`deep 1 --style note` و`bring 1` و`drop 1` |
| سؤال عن توجيه نفسه | `tawjih about "كيف أطبق التعديلات"` |
| الإصدار 0.20.0 (المرجع) | `tawjih --tawjih 0.20.0 tree` |

**داخل Agent Zero Lite (لينكس وماك، بايثون 3.12+):** شغّله دائماً عبر توجيه (`tawjih`)، لا
`a0lite` مباشرة، وإلا بقيت إضافة توجيه نائمة. في أول مرة اختر النموذج بـ`/provider` ثم
`/model`. بعدها:

- تكلّم بالعربية، وهو يستدعي أداة `tawjih` بنفسه (القسم 4)، ويفحص توجيه كل استدعاء.
- أو اكتب أمر توجيه بنفسك: `/tree` و`/task list` و`/research papers "..."`، أو أي أمر
  بـ`/tawjih` (`/t`). هذه تعمل باسمك، لا عبر فحوص المساعد.
- الأسماء المشتركة (القسم 6) بالبادئة `t-`: `/t-init` لتوجيه، و`/init` لـA0 Lite.
- للتأكد: `/plugins` يُظهر tawjih/assistant، و`/help` يُظهر أوامر توجيه بوصف «Tawjih:».

على ويندوز يعمل المساعد المدمج بالأوامر والفحوص نفسها، بلا أوامر `/`؛ ولـA0 Lite استعمل WSL.

### In English

**Once:** clone the repository, make a project, and connect a model (for
example Ollama on your computer):

```
git clone https://github.com/AlmodinyMk/tawjih-ai
mkdir books && cd books
python ../tawjih-ai/tawjih-ai.py init
python ../tawjih-ai/tawjih-ai.py provider add local --kind ollama --model qwen3:8b
python ../tawjih-ai/tawjih-ai.py provider default local
python ../tawjih-ai/tawjih-ai.py index --model bge-m3      # search by meaning (optional)
```

With `alias tawjih="python ~/tawjih-ai/tawjih-ai.py"` (Linux, macOS) or
`tawjih-ai.cmd` (Windows):

| You want | Write |
|---|---|
| to talk to the assistant | `tawjih` |
| one message | `tawjih "tidy the chapters of branch 2"` |
| an assistant that only reads | `tawjih --profile reader` |
| Tawjih's built-in assistant, not A0 Lite | `tawjih --builtin` |
| what it staged, then apply it | `tawjih stage --show`, `tawjih stage --apply 1.2` |
| any command of section 1 | `tawjih tree`, `tawjih task list` ... |
| an A0 Lite command (section 5) | `tawjih a0 goal "..."` |
| to undo a change it made | `tawjih release list`, `tawjih release rollback NAME --yes` |
| research on the web, MCP servers | `tawjih policy set --allow-web true --yes`, `--allow-mcp true --yes` |
| a standing rule | `tawjih rules add "Write briefly"`; what the assistant proposed: `tawjih rules pending` |
| an answer in a style | "... as a note" in the message, or `tawjih assist --style research`; the styles: `tawjih styles` |
| to keep answers | `tawjih assist --keep` or `/keep` in a chat, then `tawjih saved` |
| a saved answer into a face or the tree | `tawjih saved bring e1d13b --to 1.2 --side science`, `tawjih saved link e1d13b --parent 1.1` |
| a Word or PDF file of it | `tawjih saved export e1d13b answer.docx` (needs Pandoc) |
| to study a paper | `tawjih study analyze 1.2`, then `study laws`, `study order`, `study examples --verify` |
| to reason through its laws | `tawjih study solve --for Wk --given m=2 a=3 d=4` |
| search by words and meaning | `tawjih search "question" --hybrid` (after `index --model bge-m3`) |
| web research, and its list | `tawjih research web "topic"`, then `research items`, `deep 1 --style note`, `bring 1`, `drop 1` |
| a question about Tawjih itself | `tawjih about "how do I apply staged changes"` |
| 0.20.0, the reference | `tawjih --tawjih 0.20.0 tree` |

**Inside Agent Zero Lite** (Linux, macOS, Python 3.12+): start it through
Tawjih (`tawjih`), never `a0lite` directly, or Tawjih's plugin stays off.
The first time, choose the model with `/provider` and `/model`. Then talk
in your words (it calls the `tawjih` tool, section 4, which Tawjih
checks), or type Tawjih's commands yourself: `/tree`, `/task list`,
`/tawjih ANY` (`/t`); names both have take `t-` (section 6). `/plugins`
shows tawjih/assistant when it is on. On Windows the built-in assistant
works the same way without `/` commands; for A0 Lite use WSL.

## 1. Tawjih's command line

`python tawjih-ai.py COMMAND ...` (or `tawjih COMMAND ...`). **Assistant**: what the assistant's tool may run (the actions it may use, when only some). **In A0 Lite**: how you type it there (`/t-NAME` where A0 Lite has the name).

| Command | Other names | What it does | Actions | Assistant | In A0 Lite |
|---|---|---|---|---|---|
| `home` |  | the home screen: the project at a glance and the commands; home TOPIC explains one |  | — | `/home` |
| `whoami` | `identity`, `هويتي` | who you are in records: an id, a name and an email in your own settings; runs, approvals, reviews and jobs note it | show, setup, set, clear | — | `/whoami` |
| `top` | `monitor`, `مراقبة` | a live board of runs on paths and files beside the computer's CPU, memory, disk, network and GPU |  | — | — |
| `observe` | `langfuse` | traces of runs for Langfuse or any OpenTelemetry collector: status, check, flush | status, check, flush | — | — |
| `init` |  | create a project |  | yes | `/t-init` |
| `new` |  | create a three-sided file |  | yes | `/t-new` |
| `open` |  | open an editor for each side of a file |  | — | — |
| `tree` |  | show trees or a branch as columns: Code, No. on tree lines, Title, Sides (H/I/C/R filled, · empty, ! = stale) |  | yes | `/tree` |
| `search` |  | search across trees or within a branch |  | yes | `/search` |
| `index` |  | build the semantic search index (embeddings of the human and reading sides) |  | — | `/index` |
| `move` | `mv` | move a file and its branch to a new parent (ids, and so paths, stay) |  | yes | `/move` |
| `rename` |  | change a file's title; AMONG deciders that name it are updated |  | yes | `/rename` |
| `copy` | `cp` | copy a file (or a branch) with its sides and contracts |  | yes | `/copy` |
| `rm` | `remove` | remove a file that no path uses (a copy stays in history/) |  | — | `/rm` |
| `split` |  | move reading passages into a new file placed after it (without --passages: list them) |  | — | `/split` |
| `merge` |  | merge B's human and reading sides into A, then remove B |  | — | `/merge` |
| `log` |  | saved versions of a file and what changed |  | yes | `/log` |
| `diff` |  | a saved version against the current file |  | — | `/diff` |
| `revert` |  | bring back sides of a saved version, or a removed file |  | — | `/revert` |
| `status` |  | only what is unfinished |  | yes | `/status` |
| `tag` |  | add tags to a file; without arguments list all tags |  | — | `/tag` |
| `untag` |  | remove tags from a file |  | — | `/untag` |
| `sync` |  | find files edited outside Tawjih and unfinished edits in work/ |  | — | `/sync` |
| `refs` |  | everything that refers to a file |  | yes | `/refs` |
| `clean` |  | find (and with --yes remove) leftovers and broken links |  | — | `/clean` |
| `audit` |  | look through code sides for what touches the system (not a sandbox) |  | — | `/audit` |
| `export` |  | the trees as one readable book (Markdown or HTML) |  | — | `/export` |
| `pack` |  | a branch or the files of paths in one zip file for another project |  | — | `/pack` |
| `unpack` |  | add a pack to this project |  | — | `/unpack` |
| `ingest` |  | turn .docx, .epub or .pdf into Markdown for deposit |  | yes | `/ingest` |
| `serve` |  | offer saved paths to other programs over HTTP on this computer |  | — | — |
| `eval` |  | run a path on test cases with known answers; or init, extract, synthesize, compare, diff, baseline, blame, promote, report |  | — | `/eval` |
| `dataset` |  | question-answer pairs as JSONL for fine-tuning tools |  | — | `/dataset` |
| `show` |  | print a file's three faces (human, machine, science) under its title, code and number |  | yes | `/show` |
| `migrate` |  | turn files made before 0.15 (one .md each) into folders of faces |  | — | `/migrate` |
| `link` |  | link a file to any file, any tree |  | — | `/link` |
| `contract` |  | show or set a file's contracts and model (expects, produces: json, json(a, b), text; 'none' clears) |  | — | `/contract` |
| `redact` |  | show what redact.txt hides before text is sent to a model; --init creates it |  | — | `/redact` |
| `stats` |  | runs, tokens, time, cost and evaluation results |  | — | `/stats` |
| `confirm` |  | record that a machine side still fits its human and reading sides (clears the stale mark) |  | — | `/confirm` |
| `check` |  | validate trees, contracts, links and paths |  | yes | `/check` |
| `tangle` |  | export code sides as Python functions, one per step |  | — | `/tangle` |
| `path` |  | define (with refs) or show a path |  | — | `/path` |
| `run` |  | execute a path step by step |  | — | `/run` |
| `cache` |  | show or empty the kept model answers |  | — | `/cache` |
| `trees` |  | list the available trees |  | — | `/trees` |
| `produce` |  | cross-tree production: select, order, extract machine sides, run, save, document |  | — | `/produce` |
| `graph` |  | draw the trees or a path (Mermaid, Markdown or Graphviz DOT) |  | — | `/graph` |
| `generate` |  | propose a path from contracts or from a goal; accept it to save it |  | — | `/generate` |
| `import` |  | split a text file on '#' headings into child files (human side), without a model |  | yes | `/import` |
| `edit` |  | have an AI provider rewrite one side |  | yes | — |
| `lock` | `freeze` | lock files: they cannot change or be removed until unlocked |  | — | `/lock` |
| `unlock` |  | unlock files |  | — | `/unlock` |
| `alias` |  | give a file other names usable as REF; without arguments, list aliases |  | — | `/alias` |
| `unalias` |  | remove aliases of a file |  | — | `/unalias` |
| `review` |  | list files not reviewed by a person or changed since; --ok marks them reviewed |  | yes | `/review` |
| `stage` |  | changes proposed by edit --stage: list, --show, --apply, --drop |  | yes | `/stage` |
| `mount` |  | use another project's files read-only; without arguments, list mounts |  | — | `/mount` |
| `unmount` |  | stop using a mounted project |  | — | `/unmount` |
| `sandbox` |  | run a file's code side in the sandbox on an input |  | — | `/sandbox` |
| `trace` |  | --impact REF, --output FILE, --cost |  | yes | `/trace` |
| `release` |  | sealed snapshots of the project: create, list, diff, verify, rollback | create, list, diff, verify, rollback | list, diff | `/release` |
| `snapshot` |  | a release named by the time |  | — | `/snapshot` |
| `seal` |  | record the digest of every file in seal.json (--sign: also with GnuPG) |  | — | `/seal` |
| `verify` |  | compare the project with seal.json |  | — | `/verify` |
| `inherit` |  | give the files under REF its model, tags, contracts... |  | — | `/inherit` |
| `template` |  | save NAME REF [--branch], list, rm NAME | save, list, rm | — | `/template` |
| `scaffold` |  | new files from a template |  | — | `/scaffold` |
| `gc` |  | remove old saved versions and cached answers (counts only, without --yes) |  | — | `/gc` |
| `compact` |  | orders 1, 2, ... and standard form for every file |  | — | `/t-compact` |
| `format` | `lint` | tidy the text of files; --check only reports |  | — | `/format` |
| `archive` |  | move a branch out of the trees; --list, --restore ID |  | — | `/archive` |
| `glossary` |  | terms defined in the human sides |  | yes | `/glossary` |
| `doctor` |  | check the project's files without trusting them |  | yes | `/doctor` |
| `repair` |  | doctor --fix |  | — | `/repair` |
| `schedule` |  | run a path --every 6h or --at HH:MM; list; --run-due runs what is due |  | to list | `/schedule` |
| `trigger` |  | run a path when files change |  | — | `/trigger` |
| `pause` |  | pause a schedule or trigger |  | — | `/t-pause` |
| `resume` |  | resume a schedule or trigger |  | — | `/t-resume` |
| `cancel` |  | cancel a schedule or trigger |  | — | `/cancel` |
| `deposit` |  | add a book to the library: text, Markdown, LaTeX, HTML or XML (PreTeXt) |  | yes | `/deposit` |
| `library` |  | list deposited books and their state |  | yes | `/library` |
| `filter` |  | have an AI provider screen a book |  | yes | `/filter` |
| `accept` |  | add the kept passages to reading sides |  | — | `/accept` |
| `read` |  | read the reading side of a file |  | yes | `/read` |
| `mcp` |  | an MCP server for AI assistants on this project (standard input and output) |  | — | — |
| `approve` |  | requests from an AI assistant (MCP) waiting for a person: list, read, run, decline |  | — | `/approve` |
| `do` |  | management statements: CREATE, EDIT, MOVE, COPY, MERGE, DELETE, CHECK, GC, PATH, REPORT, PAUSE, RESUME, CANCEL, STOP, SKIP, ROLLBACK, RESTART, STATUS (Arabic too); shown unless --run |  | yes | `/do` |
| `arch` |  | architecture lab: language-model architectures as three-faced files | create, derive, list, show, validate, set, diff, components, mutate, export, build, rank | — | `/arch` |
| `runtime` |  | where long jobs run (this computer, ssh, or your own commands for a service) and the project's jobs | list, add, rm, default, check, jobs, status, logs, cancel, collect | list, jobs, status | `/runtime` |
| `server` | `خادم` | model servers: start, watch and stop vLLM, SGLang, LMDeploy, TensorRT-LLM, Triton, Aphrodite, TabbyAPI, LiteLLM, Ollama, llama.cpp or any command | engines, list, add, set, show, start, stop, restart, status, logs, metrics, api, unit, provider, rm, gpus, prepare, bench, tune, kill | — | — |
| `batch` | `دفعة` | run a saved path on every input file of a folder, shared out among providers (one server per GPU, say) |  | — | `/batch` |
| `dashboard` | `لوحة` | the board of top in a window of its own on this computer (Tkinter), in Arabic or English, with no browser or network |  | — | — |
| `health` | `صحة` | one report: the policy, each provider (key, answer, breaker), each model server, the GPUs, the disk and the installed libraries; nothing is sent to a model |  | yes | `/health` |
| `k8s` | `عنقود` | a model server on Kubernetes: its manifest, apply, status, logs, scale, rollback, forward, delete (through kubectl) | manifest, apply, status, logs, scale, rollback, forward, delete | — | `/k8s` |
| `ansible` | `أنسبل` | a model server on your own machines as a systemd service, through ansible-playbook | playbook, run | — | `/ansible` |
| `hw` | `عتاد` | this computer's hardware: probe, affinity, compile, mlir, route, firmware, bios, sensors, vram, plan, bench, report (plans first; --run executes) |  | — | `/hw` |
| `agent` | `وكيل` | a bounded agent that plans, reads files and stages changes for review (never writes a file); run, list, show | run, list, show | — | `/agent` |
| `optimize` | `تحسين` | try other wordings of a file's instructions on cases with known answers and stage the better one for review; run, list, show, approve (اعتمد), reject (ارفض) | run, list, show, approve, اعتمد, reject, ارفض | — | `/optimize` |
| `report` | `تقرير` | reports from everything Tawjih has recorded: project, flow, deps, build, hardware, ai, errors, history, full, compare RUN RUN; events gives the unified records as JSON lines | project, flow, deps, build, hardware, ai, errors, history, full, compare, events | yes | `/report` |
| `ctl` | `تحكم` | control a running run between its steps: pause, resume, stop (resumable), cancel, skip a step; resume also starts a stopped run again | pause, resume, stop, cancel, skip | — | `/ctl` |
| `ps` | `حالة` | every operation's state: runs (running, paused, stopped), jobs, servers, schedules |  | yes | `/ps` |
| `assist` | `مساعد` | the assistant that comes with Tawjih: files, books and human language only; what it writes is staged |  | — | — |
| `a0` | `a0lite` | Agent Zero Lite's own commands in this project (Linux, macOS): a0 lists them; a0 goal ..., a0 model ...; names Tawjih also has stay apart |  | — | — |
| `judge` | `حكم` | a measured judge: a model grades or compares answers (verdicts unverified), and the judge is measured against your labels (agreement, kappa, position, length, its own answers) | run, label, show, list | — | `/judge` |
| `task` | `tasks`, `مهمة`, `مهام` | the project's tasks: add, list, start, block, done, drop, reopen, note, set, show, report, rm | add, list, show, start, block, done, drop, reopen, note, set, report, rm | add, list, show, start, block, done, drop, reopen, note, set, report | `/task` |
| `research` | `بحث` | look things up outside this computer (the web, papers, a page, a DOI) with the policy's allow_web; sources are recorded; private files are never sent | web, papers, fetch, cite, list, show, items, open, deep, bring, drop, note | web, papers, fetch, cite, list, show, items, deep, bring, drop, note | `/research` |
| `mcpc` | `موصل` | Tawjih as a client of MCP servers (tawjih.mcp.json): list, tools, call; add and rm for a person; needs the policy's allow_mcp | list, tools, call, add, rm | list, tools, call | `/mcpc` |
| `memory` | `ذاكرة` | what the assistant (or you) remembers about the project: save, find, list, forget | save, find, list, forget, consolidate | save, find, list, forget | `/memory` |
| `query` | `استعلام` | passages of the library and reading sides that answer a question, with where they are; --answer asks the model to answer from them, citing them |  | yes | `/query` |
| `about` | `عن` | Tawjih's own documentation: the sections that answer a question about Tawjih (its commands, rules, files), with where they are |  | yes | `/about` |
| `rules` | `قواعد` | standing rules for the assistant: the person adds and removes them; the assistant only proposes one, which waits for the person (accept, reject); a rule can be for one command or face (--scope) | list, add, rm, propose, pending, accept, reject, history | list, pending, propose | `/rules` |
| `study` | `دراسة`, `ادرس` | the assistant's skills for the human and science faces: analyze a paper, take out its laws, order them by need, turn them into files, match its examples (حلل، استخرج، رتب، حوّل، قابل) | analyze, laws, order, convert, examples, expr, libs, say, solve, حلل, استخرج, رتب, حول, حوّل, قابل, أمثلة, مكتبات, قل, احسب, استنتج | analyze, laws, order, convert, examples, solve, expr, libs, say | `/study` |
| `styles` | `قوالب` | the assistant's answer styles: structured, note, prose, research, report, steps, table, lesson, brief, and your own; list, show, default | list, show, default | — | `/styles` |
| `saved` | `محفوظات` | saved answers, each with its own id and topic, apart from the files: list, show, export (md, html, json; docx, odt, pdf with Pandoc), bring into a face, link into the tree (the same id), rm | list, show, export, bring, link, rm | list, show, bring, link | `/saved` |
| `sci` | `علوم` | where a request sits: its stage (framing, grounding, doing), the registry's disciplines and branches, their links; correct it; the registry | locate, parts, fix, registry, rules | — | `/sci` |
| `track` | `متابعة` | the control and development layer of a placed request: status of its elements, indicators, gates, changes (approved by a person), proposed improvements; the report |  | — | `/track` |
| `card` | `بطاقة` | concept cards: definition, laws and equations, assumptions, limitations, alternatives, references, prerequisites, worked cases; each claim with its evidence level, raised only by rules | new, add, case, check, evidence, gaps, order, from, show, list, draft, drafts, accept, reject | — | `/card` |
| `weights` | `أوزان` | the envelope's weighted input and output system: a model trained from labeled examples that suggests a request's stage and parts, an element's kind and need, and the answer's style, measured against the rules | train, eval, locate, element, show, export | — | `/weights` |
| `calc` | `احسب` | the rules at work: find a request's rules, order them, and compute those Tawjih has the code for | list, show, run, match, plan, related, audit | list, show, run, match, plan | `/calc` |
| `route` | `موجه` | choose a file's provider (here or cloud) by its work, its privacy, the policy and the breakers; status, trip and reset the breakers | explain, status, trip, reset | — | `/route` |
| `provider` |  | named providers (providers.json): address, model, key variable, retries, default, fallback chain, and a test call | list, add, set, policy, rm, default, fallback, test, breaker | list, add, set, default, test, fallback | `/t-provider` |
| `policy` |  | the project's own limits (tawjih.policy.json); it only restricts | show, set, reset | — | `/policy` |

## 1b. Each command: how to write it

Open a command to see how it is written and what each option does. `tawjih COMMAND --help` says the same in the terminal. Write `python tawjih-ai.py` in place of `tawjih` if you did not make the shortcut.

افتح الأمر لترى كيف يُكتب وما يفعله كل خيار. و`tawjih الأمر --help` يعرض الشيء نفسه في الطرفية.

<details><summary><code>home</code>: the home screen: the project at a glance and the commands; home TOPIC explains one</summary>

```
tawjih home [TOPIC]
```

| Argument | What it does |
|---|---|
| `[TOPIC]` | one of: start, files, paths, contracts, providers, safety, mcp, arch, agents, hardware, top, servers, langfuse, training |

</details>

<details><summary><code>whoami</code> (identity, هويتي): who you are in records: an id, a name and an email in your own settings; runs, approvals, reviews and jobs note it</summary>

```
tawjih whoami [{show,setup,set,clear}] [options]
```

| Argument | What it does |
|---|---|
| `[{show,setup,set,clear}]` | setup asks the questions of the first use again |
| `--name NAME` | set: your name |
| `--email EMAIL` | set: your email (kept in your settings; in records only with --record email) |
| `--id ID` | set: your id, such as an ORCID (default: one made for you, u-XXXXXXXX) |
| `--record {name,id,email,none}` | set: what records note: name (id and name, the default), id, email (also the email), none |
| `--json` | show: as JSON |

</details>

<details><summary><code>top</code> (monitor, مراقبة): a live board of runs on paths and files beside the computer's CPU, memory, disk, network and GPU</summary>

```
tawjih top [options]
```

| Argument | What it does |
|---|---|
| `--interval S` | seconds between refreshes (default 2; + and - change it) |
| `--once` | print one frame and stop |
| `--json` | print what the board shows as JSON |
| `--width WIDTH` | ==SUPPRESS== |
| `--height HEIGHT` | ==SUPPRESS== |
| `--ascii` | plain characters for fonts without box drawing |
| `--color {auto,always,never}` | — |
| `--min-free MIB` | a GPU with less free memory is shown in red and left out of the GPUs free for --gpus auto (default 8000) |
| `--lang {ar,en}` | the board's language: ar (Arabic) or en (English, the default); L switches it |
| `--arabic` | the same as --lang ar |

</details>

<details><summary><code>observe</code> (langfuse): traces of runs for Langfuse or any OpenTelemetry collector: status, check, flush</summary>

```
tawjih observe [{status,check,flush}]
```

| Argument | What it does |
|---|---|
| `[{status,check,flush}]` | — |

</details>

<details><summary><code>init</code>: create a project</summary>

```
tawjih init
```

</details>

<details><summary><code>new</code>: create a three-sided file</summary>

```
tawjih new TITLE [options]
```

| Argument | What it does |
|---|---|
| `TITLE` | — |
| `--parent PARENT` | id or number of the parent file |
| `--level LEVEL` | 1-6 or name; default: parent level + 1 |
| `--model MODEL` | preferred model for this file |
| `--open` | open the editors on the new file |

</details>

<details><summary><code>open</code>: open an editor for each side of a file</summary>

```
tawjih open REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--editor EDITOR` | editor command (default: TAWJIH_EDITOR, VISUAL, EDITOR, then notepad on Windows or nano/vim) |
| `--reading` | open the reading side even when it is empty |
| `--discard` | throw away the text left by an unfinished edit |
| `--split` | open the machine side as two files, instructions.md and code.py (always done for VS Code) |
| `--type TYPE` | only this face: human, machine or science (بشري، آلي، علمي); may be given more than once |

</details>

<details><summary><code>tree</code>: show trees or a branch as columns: Code, No. on tree lines, Title, Sides (H/I/C/R filled, · empty, ! = stale)</summary>

```
tawjih tree [REF] [options]
```

| Argument | What it does |
|---|---|
| `[REF]` | a branch to display (its number or id) |
| `--branch BRANCH` | the same, as an option |

</details>

<details><summary><code>search</code>: search across trees or within a branch</summary>

```
tawjih search QUERY [options]
```

| Argument | What it does |
|---|---|
| `QUERY` | text to search for |
| `--branch BRANCH` | limit search to this branch id or number |
| `--side {H,I,C,R,h,i,c,r,human,instructions,code,reading}` | limit search to one side |
| `--tag TAG` | only files with this tag |
| `--rank` | rank by relevance (BM25), any of the words |
| `--semantic` | rank by meaning, with the index built by: index |
| `--hybrid` | rank by both words (BM25) and meaning (the index), fused by rank: the best of both, Arabic and English |
| `--top TOP` | results shown with --rank, --semantic or --hybrid |

</details>

<details><summary><code>index</code>: build the semantic search index (embeddings of the human and reading sides)</summary>

```
tawjih index [options]
```

| Argument | What it does |
|---|---|
| `--backend {ollama,openai}` | — |
| `--model MODEL` | embedding model (default: TAWJIH_EMBED_MODEL, else nomic-embed-text; for Arabic and English together and long passages: bge-m3) |
| `--no-books` | leave the deposited books out (by default their paragraphs are indexed too, for query) |

</details>

<details><summary><code>move</code> (mv): move a file and its branch to a new parent (ids, and so paths, stay)</summary>

```
tawjih move REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--to REF` | the new parent |
| `--root` | make it the root of a new tree |
| `--position POSITION` | place among the new siblings |
| `--before REF` | — |
| `--after REF` | — |
| `--level LEVEL` | with --root: the level of the new root |

</details>

<details><summary><code>rename</code>: change a file's title; AMONG deciders that name it are updated</summary>

```
tawjih rename REF TITLE [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `TITLE` | — |
| `--no-update` | leave the instructions of AMONG deciders as they are |

</details>

<details><summary><code>copy</code> (cp): copy a file (or a branch) with its sides and contracts</summary>

```
tawjih copy REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--to REF` | the new parent |
| `--root` | make it the root of a new tree |
| `--branch` | copy everything under it too |
| `--title TITLE` | title of the copy |

</details>

<details><summary><code>rm</code> (remove): remove a file that no path uses (a copy stays in history/)</summary>

```
tawjih rm REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--branch` | remove everything under it too |
| `--unlink` | also remove links to it from other files |
| `--yes` | really remove |

</details>

<details><summary><code>split</code>: move reading passages into a new file placed after it (without --passages: list them)</summary>

```
tawjih split REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--passages PASSAGES` | numbers and ranges, such as 3-5,7 |
| `--title TITLE` | title of the new file |

</details>

<details><summary><code>merge</code>: merge B's human and reading sides into A, then remove B</summary>

```
tawjih merge A B [options]
```

| Argument | What it does |
|---|---|
| `A` | — |
| `B` | — |
| `--keep` | keep B |

</details>

<details><summary><code>log</code>: saved versions of a file and what changed</summary>

```
tawjih log REF
```

| Argument | What it does |
|---|---|
| `REF` | — |

</details>

<details><summary><code>diff</code>: a saved version against the current file</summary>

```
tawjih diff REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--version VERSION` | 1 is the newest saved version (see: log) |
| `--side SIDE` | human, instructions, code, machine or reading (repeatable) |

</details>

<details><summary><code>revert</code>: bring back sides of a saved version, or a removed file</summary>

```
tawjih revert REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--version VERSION` | 1 is the newest saved version (see: log) |
| `--side SIDE` | human, instructions, code, machine or reading (default: all four) |
| `--header` | also the title, links, model, contracts and tags |

</details>

<details><summary><code>status</code>: only what is unfinished</summary>

```
tawjih status [options]
```

| Argument | What it does |
|---|---|
| `--branch BRANCH` | limit to this branch |

</details>

<details><summary><code>tag</code>: add tags to a file; without arguments list all tags</summary>

```
tawjih tag [REF] [TAGS ...]
```

| Argument | What it does |
|---|---|
| `[REF]` | — |
| `[TAGS ...]` | — |

</details>

<details><summary><code>untag</code>: remove tags from a file</summary>

```
tawjih untag REF TAGS [...]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `TAGS [...]` | — |

</details>

<details><summary><code>sync</code>: find files edited outside Tawjih and unfinished edits in work/</summary>

```
tawjih sync [options]
```

| Argument | What it does |
|---|---|
| `--confirm-machine` | machine sides edited by hand count as rebuilt |
| `--clean-work` | remove unfinished edits left in work/ |
| `--watch SECONDS` | check again every SECONDS until Ctrl+C |

</details>

<details><summary><code>refs</code>: everything that refers to a file</summary>

```
tawjih refs REF
```

| Argument | What it does |
|---|---|
| `REF` | — |

</details>

<details><summary><code>clean</code>: find (and with --yes remove) leftovers and broken links</summary>

```
tawjih clean [options]
```

| Argument | What it does |
|---|---|
| `--runs DAYS` | also run records older than DAYS |
| `--yes` | really clean |

</details>

<details><summary><code>audit</code>: look through code sides for what touches the system (not a sandbox)</summary>

```
tawjih audit [REF] [options]
```

| Argument | What it does |
|---|---|
| `[REF]` | a file or branch (default: all) |
| `--path PATH` | the code steps of a path |

</details>

<details><summary><code>export</code>: the trees as one readable book (Markdown or HTML)</summary>

```
tawjih export [options]
```

| Argument | What it does |
|---|---|
| `--branch BRANCH` | only this branch |
| `--format {md,html}` | default: from the -o extension, else md |
| `--machine` | include the machine sides |
| `--no-reading` | leave out the reading passages |
| `--no-mathjax` | HTML without MathJax (formulas stay as LaTeX text; otherwise MathJax is loaded from the web) |
| `--out OUT` | output file (default: print) |

</details>

<details><summary><code>pack</code>: a branch or the files of paths in one zip file for another project</summary>

```
tawjih pack [options]
```

| Argument | What it does |
|---|---|
| `--branch REF` | — |
| `--path NAME` | — |
| `--out OUT` | — |

</details>

<details><summary><code>unpack</code>: add a pack to this project</summary>

```
tawjih unpack FILE [options]
```

| Argument | What it does |
|---|---|
| `FILE` | — |
| `--parent PARENT` | put its trees under this file |
| `--new-ids` | give the files new ids (needed when they clash) |

</details>

<details><summary><code>ingest</code>: turn .docx, .epub or .pdf into Markdown for deposit</summary>

```
tawjih ingest FILE [options]
```

| Argument | What it does |
|---|---|
| `FILE` | — |
| `--out OUT` | output file (default: FILE.md) |
| `--deposit` | deposit the result too |
| `--with {auto,docling,marker,pandoc,pdftotext,builtin}` | converter (default auto: the best one installed) |

</details>

<details><summary><code>serve</code>: offer saved paths to other programs over HTTP on this computer</summary>

```
tawjih serve [options]
```

| Argument | What it does |
|---|---|
| `--host HOST` | — |
| `--port PORT` | — |
| `--backend PROVIDER` | — |
| `--paths PATHS` | only these paths, comma separated |
| `--token TOKEN` | access token (default: TAWJIH_TOKEN, else a new one is printed) |
| `--allow-code` | allow paths with code steps |
| `--resume` | take kept answers from the cache |
| `--retries N` | ask a model again up to N times when its answer breaks the contract (default: each file's retries line) |
| `--approve {ask,auto,deny}` | steps marked approve: ask on the terminal (default on a terminal), auto, or deny (default otherwise) |
| `--sandbox` | run code steps in a separate, limited process |
| `--code-timeout SECONDS` | — |

</details>

<details><summary><code>eval</code>: run a path on test cases with known answers; or init, extract, synthesize, compare, diff, baseline, blame, promote, report</summary>

```
tawjih eval [ACTION] NAME [...] [options]
```

| Argument | What it does |
|---|---|
| `[ACTION] NAME [...]` | a path name, or an action and a path name |
| `--direct` | ask the model each case directly, without the path (for compare) |
| `--judge MODEL` | grade cases with match judge by asking this model |
| `--judge-backend PROVIDER` | provider of the judge (default: --backend) |
| `--repeat N` | run each case N times, asking the model each time (a live check of a model that does not always answer the same) |
| `--min-pass K` | with --repeat: a case passes when at least K of its N runs pass (default: all N) |
| `--fail-fast` | stop at the first failed case and show it |
| `--branch BRANCH` | extract, synthesize: only this branch |
| `--split {train,eval,ignore}` | extract: which files (default eval) |
| `--count COUNT` | synthesize: how many cases to propose |
| `--accept` | synthesize: add the proposed cases |
| `--save` | baseline: save the latest evaluation as baseline |
| `--baseline` | diff: compare with the baseline |
| `--case CASE` | blame, promote: only this case |
| `--to REF` | promote: the file whose examples get the cases |
| `--out OUT` | report: output file |
| `--cases CASES` | JSONL file (default: paths/NAME.cases.jsonl) |
| `--backend PROVIDER` | — |
| `--model MODEL` | model for every step |
| `--allow-code` | — |
| `--resume` | take kept answers from the cache |
| `--retries N` | ask a model again up to N times when its answer breaks the contract (default: each file's retries line) |
| `--approve {ask,auto,deny}` | steps marked approve: ask on the terminal (default on a terminal), auto, or deny (default otherwise) |
| `--sandbox` | run code steps in a separate, limited process |
| `--code-timeout SECONDS` | — |

</details>

<details><summary><code>dataset</code>: question-answer pairs as JSONL for fine-tuning tools</summary>

```
tawjih dataset [options]
```

| Argument | What it does |
|---|---|
| `--out OUT` | — |
| `--source {eval,examples,runs,steps,cards}` | passed evaluations (default), the examples sides, finished runs, each model step, or the concept cards (only what is checked: computed, empirical, proven) |
| `--min-level {computed,empirical,proven}` | cards: the least evidence a claim needs to be taught (default computed) |
| `--branch BRANCH` | examples: only this branch |
| `--split {train,eval,ignore}` | examples: which files (default train) |
| `--with-rules` | examples: put the file's instructions before each question |
| `--repeat-by-weight` | examples: repeat each by its file's weight |
| `--dpo FILE` | examples: also write preference pairs from BAD: lines |
| `--path PATH` | only this path |
| `--step STEP` | with --source steps: only this file id |
| `--include-failed` | with --source eval: failed cases too |
| `--format {chat,prompt}` | — |
| `--meta` | add where each example came from |

</details>

<details><summary><code>show</code>: print a file's three faces (human, machine, science) under its title, code and number</summary>

```
tawjih show REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--type TYPE` | only this face: human, machine or science (بشري، آلي، علمي); may be given more than once |
| `--raw` | the whole file as one text, with its header |

</details>

<details><summary><code>migrate</code>: turn files made before 0.15 (one .md each) into folders of faces</summary>

```
tawjih migrate [options]
```

| Argument | What it does |
|---|---|
| `--yes` | — |

</details>

<details><summary><code>link</code>: link a file to any file, any tree</summary>

```
tawjih link SRC DST [options]
```

| Argument | What it does |
|---|---|
| `SRC` | — |
| `DST` | — |
| `--type TYPE` | — |

</details>

<details><summary><code>contract</code>: show or set a file's contracts and model (expects, produces: json, json(a, b), text; 'none' clears)</summary>

```
tawjih contract REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--expects EXPECTS` | contract on the step's input |
| `--produces PRODUCES` | contract on the step's output |
| `--expects-schema FILE` | a JSON Schema for the input: copied to schemas/ and used as schema(NAME) |
| `--produces-schema FILE` | a JSON Schema for the output |
| `--model MODEL` | the model this file's step uses |
| `--retries RETRIES` | 0-9: ask the model again when its answer breaks the produces contract |
| `--fallback REF` | a file run instead when this step fails (same input) |
| `--approve APPROVE` | before, after or both: a person approves the step |
| `--split SPLIT` | train, eval or ignore: where the file's examples go |
| `--weight WEIGHT` | importance of the file's examples in training data (a number, default 1) |
| `--each EACH` | yes, or the key of a list in the input: the step runs once per item (FOR EACH) |

</details>

<details><summary><code>redact</code>: show what redact.txt hides before text is sent to a model; --init creates it</summary>

```
tawjih redact [TEXT] [options]
```

| Argument | What it does |
|---|---|
| `[TEXT]` | text to try (or --file) |
| `--file FILE` | a file to try |
| `--init` | create redact.txt with the built-in patterns |

</details>

<details><summary><code>stats</code>: runs, tokens, time, cost and evaluation results</summary>

```
tawjih stats [options]
```

| Argument | What it does |
|---|---|
| `--path PATH` | only this path |
| `--days DAYS` | only the last DAYS days |

</details>

<details><summary><code>confirm</code>: record that a machine side still fits its human and reading sides (clears the stale mark)</summary>

```
tawjih confirm REF [...] [options]
```

| Argument | What it does |
|---|---|
| `REF [...]` | — |
| `--examples` | confirm the examples side instead |

</details>

<details><summary><code>check</code>: validate trees, contracts, links and paths</summary>

```
tawjih check [options]
```

| Argument | What it does |
|---|---|
| `--branch BRANCH` | limit check to a specific branch |

</details>

<details><summary><code>tangle</code>: export code sides as Python functions, one per step</summary>

```
tawjih tangle [options]
```

| Argument | What it does |
|---|---|
| `--branch BRANCH` | id or number of a branch to export |
| `--path PATH` | export code steps of a saved path in order |
| `--out OUT` | output .py file path |

</details>

<details><summary><code>path</code>: define (with refs) or show a path</summary>

```
tawjih path NAME [REFS ...]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `[REFS ...]` | files (ids or numbers) joined by TO, AND, IF, ELSE, AMONG, THROUGH, LINK, CALL, with EACH, APPROVE, USING, RETRY, UNTIL, PICK (see SPEC.md); ',', '/', '؛' or '،' between statements |

</details>

<details><summary><code>run</code>: execute a path step by step</summary>

```
tawjih run NAME [options]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `--input INPUT` | — |
| `--input-file INPUT_FILE` | — |
| `--backend PROVIDER` | — |
| `--retries N` | ask a model again up to N times when its answer breaks the contract (default: each file's retries line) |
| `--approve {ask,auto,deny}` | steps marked approve: ask on the terminal (default on a terminal), auto, or deny (default otherwise) |
| `--sandbox` | run code steps in a separate, limited process |
| `--max-workers N` | run up to N steps whose inputs are ready at the same time (default 1: one by one) |
| `--on-failure {stop,continue}` | continue: leave a failed step out and skip what needs it, instead of stopping |
| `--chaos RULE` | test retries, fallbacks and breakers with injected trouble: fail@STEP, fail=429@STEP, slow=3s@STEP, fail@provider:NAME, or @* for every call (repeatable); the run is marked, and kept answers are not reused |
| `--trace` | send the run as a trace to Langfuse (or another OpenTelemetry collector); see: tawjih observe status |
| `--trace-no-content` | with --trace: only names, times, models and counts, no texts |
| `--trace-session ID` | with --trace: a session that groups traces |
| `--iterate N` | run the whole path up to N times, each round on the result of the one before (like ITERATE N) |
| `--until COND` | with --iterate: stop when the result meets this word, NOT word, or key=value |
| `--code-timeout SECONDS` | stop a code step that runs longer (default 60; 0 for no limit) |
| `--allow-code` | execute Python in the code sections (not sandboxed) |
| `--model MODEL` | model name (default: the TAWJIH_MODEL environment variable) |
| `--resume` | reuse kept answers for steps whose prompt, provider and model are unchanged |
| `--redo REF` | with --resume: ask this step again (repeatable) |
| `--no-cache` | do not keep the model's answers in cache/ |
| `--from REF` | start again from this step: it and every step after it are asked again, the ones before come from the kept answers (implies --resume) |
| `--input-from RUN` | the input of an earlier run (its id, last, or a path's name) |
| `--skip REF[=OUTPUT]` | do not run this step: with =OUTPUT pass that on, without it leave it out and skip what needs it (repeatable) |

</details>

<details><summary><code>cache</code>: show or empty the kept model answers</summary>

```
tawjih cache [options]
```

| Argument | What it does |
|---|---|
| `--clear` | remove them all |

</details>

<details><summary><code>trees</code>: list the available trees</summary>

```
tawjih trees
```

</details>

<details><summary><code>produce</code>: cross-tree production: select, order, extract machine sides, run, save, document</summary>

```
tawjih produce NAME [REFS ...] [options]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `[REFS ...]` | files from any tree (ids or numbers) joined by the words of the path language (TO, AND, IF, ELSE, AMONG, THROUGH, LINK, CALL ...); ',' or '/' between statements; omit to reuse NAME |
| `--plan` | show and validate the plan without running it |
| `--input INPUT` | — |
| `--input-file INPUT_FILE` | — |
| `--backend PROVIDER` | — |
| `--retries N` | ask a model again up to N times when its answer breaks the contract (default: each file's retries line) |
| `--approve {ask,auto,deny}` | steps marked approve: ask on the terminal (default on a terminal), auto, or deny (default otherwise) |
| `--sandbox` | run code steps in a separate, limited process |
| `--max-workers N` | run up to N steps whose inputs are ready at the same time (default 1: one by one) |
| `--on-failure {stop,continue}` | continue: leave a failed step out and skip what needs it, instead of stopping |
| `--chaos RULE` | test retries, fallbacks and breakers with injected trouble: fail@STEP, fail=429@STEP, slow=3s@STEP, fail@provider:NAME, or @* for every call (repeatable); the run is marked, and kept answers are not reused |
| `--trace` | send the run as a trace to Langfuse (or another OpenTelemetry collector); see: tawjih observe status |
| `--trace-no-content` | with --trace: only names, times, models and counts, no texts |
| `--trace-session ID` | with --trace: a session that groups traces |
| `--iterate N` | run the whole path up to N times, each round on the result of the one before (like ITERATE N) |
| `--until COND` | with --iterate: stop when the result meets this word, NOT word, or key=value |
| `--code-timeout SECONDS` | stop a code step that runs longer (default 60; 0 for no limit) |
| `--allow-code` | execute Python in the code sections (not sandboxed) |
| `--model MODEL` | model name (default: the TAWJIH_MODEL environment variable) |
| `--resume` | reuse kept answers for steps whose prompt, provider and model are unchanged |
| `--redo REF` | with --resume: ask this step again (repeatable) |
| `--no-cache` | do not keep the model's answers in cache/ |
| `--from REF` | start again from this step: it and every step after it are asked again, the ones before come from the kept answers (implies --resume) |
| `--input-from RUN` | the input of an earlier run (its id, last, or a path's name) |
| `--skip REF[=OUTPUT]` | do not run this step: with =OUTPUT pass that on, without it leave it out and skip what needs it (repeatable) |

</details>

<details><summary><code>graph</code>: draw the trees or a path (Mermaid, Markdown or Graphviz DOT)</summary>

```
tawjih graph [options]
```

| Argument | What it does |
|---|---|
| `--path PATH` | draw this saved path instead of the trees |
| `--branch BRANCH` | draw only this branch of the trees |
| `--format {mermaid,md,dot}` | md (Mermaid in Markdown, shown as a picture on GitHub), mermaid, or dot; default: from the -o extension (.mmd, .dot or .gv), else md |
| `--out OUT` | write to this file |

</details>

<details><summary><code>generate</code>: propose a path from contracts or from a goal; accept it to save it</summary>

```
tawjih generate NAME [options]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `--start START` | first file (with --end): link by contracts |
| `--end END` | last file (with --start) |
| `--goal GOAL` | what the path should do: a model proposes it |
| `--scope SCOPE` | only files under this branch |
| `--backend PROVIDER` | — |
| `--model MODEL` | model name (default: TAWJIH_MODEL) |
| `--accept` | turn the reviewed proposal into a path |
| `--replace` | with --accept: overwrite a path of the same name |

</details>

<details><summary><code>import</code>: split a text file on '#' headings into child files (human side), without a model</summary>

```
tawjih import FILE [options]
```

| Argument | What it does |
|---|---|
| `FILE` | — |
| `--parent PARENT` | — |

</details>

<details><summary><code>edit</code>: have an AI provider rewrite one side</summary>

```
tawjih edit REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--side {human,instructions,code,reading,examples}` | — |
| `--ask ASK` | what the model should do |
| `--source SOURCE` | text file given to the model as material |
| `--backend PROVIDER` | — |
| `--model MODEL` | model name (default: the TAWJIH_MODEL environment variable) |
| `--yes` | save without asking |
| `--stage` | keep the change in stage/ for review instead |

</details>

<details><summary><code>lock</code> (freeze): lock files: they cannot change or be removed until unlocked</summary>

```
tawjih lock REF [...] [options]
```

| Argument | What it does |
|---|---|
| `REF [...]` | — |
| `--branch` | the whole branch under each REF |

</details>

<details><summary><code>unlock</code>: unlock files</summary>

```
tawjih unlock REF [...] [options]
```

| Argument | What it does |
|---|---|
| `REF [...]` | — |
| `--branch` | the whole branch under each REF |

</details>

<details><summary><code>alias</code>: give a file other names usable as REF; without arguments, list aliases</summary>

```
tawjih alias [REF] [NAMES ...]
```

| Argument | What it does |
|---|---|
| `[REF]` | — |
| `[NAMES ...]` | — |

</details>

<details><summary><code>unalias</code>: remove aliases of a file</summary>

```
tawjih unalias REF NAMES [...]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `NAMES [...]` | — |

</details>

<details><summary><code>review</code>: list files not reviewed by a person or changed since; --ok marks them reviewed</summary>

```
tawjih review [REF ...] [options]
```

| Argument | What it does |
|---|---|
| `[REF ...]` | — |
| `--branch` | the whole branch under each REF |
| `--ok` | — |

</details>

<details><summary><code>stage</code>: changes proposed by edit --stage: list, --show, --apply, --drop</summary>

```
tawjih stage [REF] [options]
```

| Argument | What it does |
|---|---|
| `[REF]` | — |
| `--show` | — |
| `--apply` | — |
| `--drop` | — |

</details>

<details><summary><code>mount</code>: use another project's files read-only; without arguments, list mounts</summary>

```
tawjih mount [WHERE] [options]
```

| Argument | What it does |
|---|---|
| `[WHERE]` | the other project's folder |
| `--name NAME` | mount name (default: the folder name) |

</details>

<details><summary><code>unmount</code>: stop using a mounted project</summary>

```
tawjih unmount NAME
```

| Argument | What it does |
|---|---|
| `NAME` | — |

</details>

<details><summary><code>sandbox</code>: run a file's code side in the sandbox on an input</summary>

```
tawjih sandbox REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--input INPUT` | — |
| `--input-file INPUT_FILE` | — |
| `--timeout TIMEOUT` | — |
| `--memory MEMORY` | memory limit in MB (default 512) |

</details>

<details><summary><code>trace</code>: --impact REF, --output FILE, --cost</summary>

```
tawjih trace [options]
```

| Argument | What it does |
|---|---|
| `--impact REF` | — |
| `--output FILE` | — |
| `--cost` | — |
| `--path PATH` | with --cost: only this path |

</details>

<details><summary><code>release</code>: sealed snapshots of the project: create, list, diff, verify, rollback</summary>

```
tawjih release {create,list,diff,verify,rollback} [NAMES ...] [options]
```

| Argument | What it does |
|---|---|
| `{create,list,diff,verify,rollback}` | — |
| `[NAMES ...]` | — |
| `--note NOTE` | — |
| `--yes` | — |
| `--force` | rollback: even when locked files would change |

</details>

<details><summary><code>snapshot</code>: a release named by the time</summary>

```
tawjih snapshot [options]
```

| Argument | What it does |
|---|---|
| `--note NOTE` | — |

</details>

<details><summary><code>seal</code>: record the digest of every file in seal.json (--sign: also with GnuPG)</summary>

```
tawjih seal [options]
```

| Argument | What it does |
|---|---|
| `--sign` | — |

</details>

<details><summary><code>verify</code>: compare the project with seal.json</summary>

```
tawjih verify
```

</details>

<details><summary><code>inherit</code>: give the files under REF its model, tags, contracts...</summary>

```
tawjih inherit REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--fields FIELDS` | comma separated, from: model, expects, produces, tags, split, weight, retries, approve (default model,tags,split,weight) |
| `--overwrite` | also where the files have their own value |

</details>

<details><summary><code>template</code>: save NAME REF [--branch], list, rm NAME</summary>

```
tawjih template {save,list,rm} [ARGS ...] [options]
```

| Argument | What it does |
|---|---|
| `{save,list,rm}` | — |
| `[ARGS ...]` | — |
| `--branch` | — |

</details>

<details><summary><code>scaffold</code>: new files from a template</summary>

```
tawjih scaffold NAME [options]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `--parent PARENT` | — |
| `--title TITLE` | title of the first new file |

</details>

<details><summary><code>gc</code>: remove old saved versions and cached answers (counts only, without --yes)</summary>

```
tawjih gc [options]
```

| Argument | What it does |
|---|---|
| `--keep KEEP` | versions kept per file (default 10) |
| `--days DAYS` | also drop versions older than this |
| `--cache-days CACHE_DAYS` | drop cached answers older than this |
| `--yes` | — |

</details>

<details><summary><code>compact</code>: orders 1, 2, ... and standard form for every file</summary>

```
tawjih compact
```

</details>

<details><summary><code>format</code> (lint): tidy the text of files; --check only reports</summary>

```
tawjih format [options]
```

| Argument | What it does |
|---|---|
| `--branch BRANCH` | — |
| `--check` | — |

</details>

<details><summary><code>archive</code>: move a branch out of the trees; --list, --restore ID</summary>

```
tawjih archive [REF] [options]
```

| Argument | What it does |
|---|---|
| `[REF]` | — |
| `--list` | — |
| `--restore ID` | — |
| `--yes` | — |

</details>

<details><summary><code>glossary</code>: terms defined in the human sides</summary>

```
tawjih glossary [options]
```

| Argument | What it does |
|---|---|
| `--branch BRANCH` | — |
| `--conflicts` | only terms defined differently in several files |
| `--out OUT` | — |

</details>

<details><summary><code>doctor</code>: check the project's files without trusting them</summary>

```
tawjih doctor [options]
```

| Argument | What it does |
|---|---|
| `--fix` | — |

</details>

<details><summary><code>repair</code>: doctor --fix</summary>

```
tawjih repair [options]
```

| Argument | What it does |
|---|---|
| `--fix` | ==SUPPRESS== |

</details>

<details><summary><code>schedule</code>: run a path --every 6h or --at HH:MM; list; --run-due runs what is due</summary>

```
tawjih schedule [NAME] [options]
```

| Argument | What it does |
|---|---|
| `[NAME]` | — |
| `--every EVERY` | — |
| `--at AT` | — |
| `--run-due` | — |
| `--path PATH` | the path to run |
| `--input INPUT` | — |
| `--input-file INPUT_FILE` | relative to the project |
| `--backend PROVIDER` | — |
| `--model MODEL` | — |
| `--allow-code` | — |

</details>

<details><summary><code>trigger</code>: run a path when files change</summary>

```
tawjih trigger NAME [options]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `--on-change REF,REF` | — |
| `--path PATH` | the path to run |
| `--input INPUT` | — |
| `--input-file INPUT_FILE` | relative to the project |
| `--backend PROVIDER` | — |
| `--model MODEL` | — |
| `--allow-code` | — |

</details>

<details><summary><code>pause</code>: pause a schedule or trigger</summary>

```
tawjih pause NAME
```

| Argument | What it does |
|---|---|
| `NAME` | — |

</details>

<details><summary><code>resume</code>: resume a schedule or trigger</summary>

```
tawjih resume NAME
```

| Argument | What it does |
|---|---|
| `NAME` | — |

</details>

<details><summary><code>cancel</code>: cancel a schedule or trigger</summary>

```
tawjih cancel NAME
```

| Argument | What it does |
|---|---|
| `NAME` | — |

</details>

<details><summary><code>deposit</code>: add a book to the library: text, Markdown, LaTeX, HTML or XML (PreTeXt)</summary>

```
tawjih deposit FILE [options]
```

| Argument | What it does |
|---|---|
| `FILE` | — |
| `--part N\|TITLE` | keep only this top-level division (chapter), by number or title; repeat for more. Depositing the whole book this way keeps its own numbering |

</details>

<details><summary><code>library</code>: list deposited books and their state</summary>

```
tawjih library
```

</details>

<details><summary><code>filter</code>: have an AI provider screen a book</summary>

```
tawjih filter BOOK [options]
```

| Argument | What it does |
|---|---|
| `BOOK` | book id (or its first characters) |
| `--parent PARENT` | limit targets to this file's subtree |
| `--ask ASK` | extra filtering criteria |
| `--size SIZE` | passage size when the book has no '#' headings |
| `--backend PROVIDER` | — |
| `--model MODEL` | model name (default: the TAWJIH_MODEL environment variable) |

</details>

<details><summary><code>accept</code>: add the kept passages to reading sides</summary>

```
tawjih accept BOOK
```

| Argument | What it does |
|---|---|
| `BOOK` | — |

</details>

<details><summary><code>read</code>: read the reading side of a file</summary>

```
tawjih read REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--all` | include the subtree |

</details>

<details><summary><code>mcp</code>: an MCP server for AI assistants on this project (standard input and output)</summary>

```
tawjih mcp [options]
```

| Argument | What it does |
|---|---|
| `--allow-write` | new files, contracts, links, moves, paths, and proposals for sides (applied by a person) |
| `--allow-run` | run and evaluate paths |
| `--allow-code` | let runs execute code steps (always sandboxed) |
| `--backend PROVIDER` | the provider for runs (fixed for the session) |
| `--model MODEL` | the model for runs |
| `--human-approval {always,run,never}` | what a person approves: always (writes and runs, the default), run (runs only), never |
| `--run-ttl HOURS` | how long a durable run may work, and how long it is kept once ended, before it expires (default 24) |

</details>

<details><summary><code>approve</code>: requests from an AI assistant (MCP) waiting for a person: list, read, run, decline</summary>

```
tawjih approve [ID ...] [options]
```

| Argument | What it does |
|---|---|
| `[ID ...]` | — |
| `--yes` | run them |
| `--no` | decline them |

</details>

<details><summary><code>do</code>: management statements: CREATE, EDIT, MOVE, COPY, MERGE, DELETE, CHECK, GC, PATH, REPORT, PAUSE, RESUME, CANCEL, STOP, SKIP, ROLLBACK, RESTART, STATUS (Arabic too); shown unless --run</summary>

```
tawjih do [STATEMENTS ...] [options]
```

| Argument | What it does |
|---|---|
| `[STATEMENTS ...]` | — |
| `--file FILE` | a script of statements, one per line |
| `--run` | run them in order |
| `--yes` | let DELETE, GC and MERGE remove, and EDIT save |
| `--backend PROVIDER` | for EDIT, unless it says USING a provider |

</details>

<details><summary><code>arch</code>: architecture lab: language-model architectures as three-faced files</summary>

```
tawjih arch {create,derive,list,show,validate,set,diff,components,mutate,export,build,rank} [ARGS ...] [options]
```

| Argument | What it does |
|---|---|
| `{create,derive,list,show,validate,set,diff,components,mutate,export,build,rank}` | — |
| `[ARGS ...]` | — |
| `--preset PRESET` | create: tiny, small, llama-7b-like, gpt2-like, moe-small |
| `--parent PARENT` | create: the file to put it under |
| `--set KEY=VALUE` | create, derive: change a key |
| `--count COUNT` | mutate: how many variants |
| `--by {params,kv,speed}` | rank: order |
| `--out OUT` | export: the folder for config.json |
| `--runtime NAME` | build: where to run it (tawjih runtime list) |
| `--python PYTHON` | build: the Python with torch and transformers |
| `--run` | build: start it |
| `--yes` | mutate: make the variants; build: allow a runtime off this computer |
| `--force` | set: keep an invalid change; build: a large model |

</details>

<details><summary><code>runtime</code>: where long jobs run (this computer, ssh, or your own commands for a service) and the project's jobs</summary>

```
tawjih runtime {list,add,rm,default,check,jobs,status,logs,cancel,collect} [ARGS ...] [options]
```

| Argument | What it does |
|---|---|
| `{list,add,rm,default,check,jobs,status,logs,cancel,collect}` | — |
| `[ARGS ...]` | — |
| `--kind {local,ssh,command}` | — |
| `--host HOST` | ssh: user@machine (your ssh keys are used; nothing is stored) |
| `--python RT_PYTHON` | the Python there (default python3) |
| `--workdir WORKDIR` | ssh, command: the folder for jobs there (default tawjih-jobs) |
| `--submit COMMAND` | command kind: the command line to submit; {job} is the job folder, {id} its id, {workdir} |
| `--status COMMAND` | command kind: the command line to status; {job} is the job folder, {id} its id, {workdir} |
| `--logs COMMAND` | command kind: the command line to logs; {job} is the job folder, {id} its id, {workdir} |
| `--cancel COMMAND` | command kind: the command line to cancel; {job} is the job folder, {id} its id, {workdir} |
| `--collect COMMAND` | command kind: the command line to collect; {job} is the job folder, {id} its id, {workdir} |
| `--check COMMAND` | command kind: the command line to check; {job} is the job folder, {id} its id, {workdir} |

</details>

<details><summary><code>server</code> (خادم): model servers: start, watch and stop vLLM, SGLang, LMDeploy, TensorRT-LLM, Triton, Aphrodite, TabbyAPI, LiteLLM, Ollama, llama.cpp or any command</summary>

```
tawjih server {engines,list,add,set,show,start,stop,restart,status,logs,metrics,api,unit,provider,rm,gpus,prepare,bench,tune,kill} [ARGS ...] [options]
```

| Argument | What it does |
|---|---|
| `{engines,list,add,set,show,start,stop,restart,status,logs,metrics,api,unit,provider,rm,gpus,prepare,bench,tune,kill}` | — |
| `[ARGS ...]` | NAME (api: NAME METHOD PATH; provider: NAME [PROVIDER]; prepare: NAME [STEP]) |
| `--engine {vllm,sglang,lmdeploy,trtllm,triton,aphrodite,tabby,litellm,ollama,llamacpp,custom}` | — |
| `--model SRV_MODEL` | model id or folder (litellm: its config file; triton: the model repository; tabby: the model's folder name) |
| `--host SRV_HOST` | address to listen on (default 127.0.0.1: this computer only) |
| `--port SRV_PORT` | — |
| `--gpus 0,1` | the GPUs it may use (CUDA_VISIBLE_DEVICES and HIP_VISIBLE_DEVICES), or auto: those with the most free memory when it starts, as many as --tp x --pp |
| `--tp N` | tensor parallel: one model split across N GPUs |
| `--pp N` | pipeline parallel: the layers split in N stages |
| `--context TOKENS` | the longest context it serves |
| `--mem FRACTION` | the share of GPU memory it may take (0.9) |
| `--kv-cache TYPE` | a smaller KV cache: fp8, int8, q8_0 ... (see: server engines) |
| `--served-name SRV_SERVED_NAME` | the model's name in requests |
| `--api-key-env VAR` | the NAME of the environment variable with the server's key; the key is never written to a file |
| `--pass ARG` | an argument given to the engine as it is (repeatable): --pass=--enable-prefix-caching |
| `--env KEY=VALUE` | an environment variable for the engine (repeatable; not for keys) |
| `--exe PATH` | the engine's program, when it is not on PATH |
| `--python PATH` | sglang, tabby: the Python that has the engine |
| `--dir FOLDER` | the folder it runs in (tabby: TabbyAPI's folder) |
| `--command "PROG ARGS"` | custom: the command line; {model}, {host} and {port} are filled in |
| `--health PATH` | custom: the health address (default /health) |
| `--provider-kind {openai,ollama,none}` | custom: how it answers (default openai) |
| `--image SRV_IMAGE` | unit --docker: the engine's container image |
| `--provider` | add, set: also make it a provider of this project |
| `--wait SECONDS` | start: wait until it answers its health check |
| `--lines LINES` | logs: how many |
| `--follow` | logs: keep showing new lines (Ctrl-C ends) |
| `--grep GREP` | metrics: only lines with this text |
| `--data DATA` | api: a JSON body |
| `--key-header NAME` | api: the header for the key (default Authorization: Bearer) |
| `--key-env VAR` | api: another variable's key, e.g. an admin key |
| `--timeout TIMEOUT` | api: seconds to wait |
| `--min-free MIB` | --gpus auto: only GPUs with this much memory free |
| `--out OUT` | prepare: the folder for the result |
| `--tool-arg ARG` | prepare: an argument given to the program as it is (repeatable) |
| `--prompt PROMPT` | bench: the prompt |
| `--prompt-file PROMPT_FILE` | bench: a file with the prompt |
| `--from-file REF` | bench: the machine side of a file of this project, as it is sent when it runs |
| `--input INPUT` | bench --from-file: the input it gets |
| `--requests REQUESTS` | bench: how many requests (default 8) |
| `--concurrency CONCURRENCY` | bench: how many at once (default 1) |
| `--max-tokens MAX_TOKENS` | bench: the longest answer (default 256) |
| `--vary` | bench: make each prompt different, so no answer comes from a cache |
| `--set KEY=VALUE` | tune: a setting by name: a common one (mem, tp, pp, context, kv_cache) or the engine's own flag without dashes (schedule-policy=lpm); true is the flag alone, an empty value removes it |
| `--restart` | tune: restart it now when it is running |
| `--port-of PORT` | kill: the process that listens on this port |
| `--yes` | kill: stop it (without: only show what it is) |
| `--all` | unit: a unit for every server and tawjih-servers.target to start and stop them together |
| `--docker` | unit: a docker run command instead of a systemd unit |

</details>

<details><summary><code>batch</code> (دفعة): run a saved path on every input file of a folder, shared out among providers (one server per GPU, say)</summary>

```
tawjih batch NAME [options]
```

| Argument | What it does |
|---|---|
| `NAME` | a saved path |
| `--inputs-dir FOLDER` | — |
| `--pattern PATTERN` | which files (default *) |
| `--backends P1,P2` | the providers that share the inputs |
| `--per-backend N` | inputs each provider takes at once (default 1) |
| `--out FOLDER` | for the answers (default runs/batch-NAME-STAMP/) |
| `--allow-code` | — |
| `--model MODEL` | — |
| `--retries N` | — |
| `--approve {auto,deny}` | steps marked approve: no one is asked in a batch (default deny) |
| `--timeout SECONDS` | stop a run that takes longer (default: no limit) |

</details>

<details><summary><code>dashboard</code> (لوحة): the board of top in a window of its own on this computer (Tkinter), in Arabic or English, with no browser or network</summary>

```
tawjih dashboard [options]
```

| Argument | What it does |
|---|---|
| `--lang {ar,en}` | the board's language: ar (Arabic, right to left, the default) or en (English); L switches it |
| `--min-free MIB` | a GPU with less free memory is shown in red |
| `--interval S` | seconds between refreshes (+ and - change it) |
| `--read-only` | show only: the keys that act on servers are off |

</details>

<details><summary><code>health</code> (صحة): one report: the policy, each provider (key, answer, breaker), each model server, the GPUs, the disk and the installed libraries; nothing is sent to a model</summary>

```
tawjih health [options]
```

| Argument | What it does |
|---|---|
| `--local` | ask nothing outside this computer (remote providers are only checked for their key) |
| `--json` | — |

</details>

<details><summary><code>k8s</code> (عنقود): a model server on Kubernetes: its manifest, apply, status, logs, scale, rollback, forward, delete (through kubectl)</summary>

```
tawjih k8s {manifest,apply,status,logs,scale,rollback,forward,delete} [NAME] [options]
```

| Argument | What it does |
|---|---|
| `{manifest,apply,status,logs,scale,rollback,forward,delete}` | — |
| `[NAME]` | a server in servers.json |
| `--image IMAGE` | the container image (by default the engine's) |
| `--replicas REPLICAS` | — |
| `--gpus N` | GPUs per pod (by default as many as the server's --gpus) |
| `--claim PVC` | a PersistentVolumeClaim holding the model, mounted at its path (or /models) |
| `--namespace NAMESPACE` | — |
| `--context CONTEXT` | a kubectl context |
| `--lines LINES` | — |
| `--local-port LOCAL_PORT` | — |
| `--out OUT` | manifest: write it here |
| `--yes` | apply, scale, rollback, delete: do it (without: apply is checked by the cluster, the others say what they would do) |

</details>

<details><summary><code>ansible</code> (أنسبل): a model server on your own machines as a systemd service, through ansible-playbook</summary>

```
tawjih ansible {playbook,run} NAME [options]
```

| Argument | What it does |
|---|---|
| `{playbook,run}` | — |
| `NAME` | a server in servers.json |
| `--hosts HOSTS` | host,user@host,... (written to servers/ansible/hosts.ini) |
| `--inventory INVENTORY` | an inventory of your own |
| `--group GROUP` | the hosts' group in the inventory (tawjih) |
| `--limit LIMIT` | only these hosts of the inventory |
| `--user USER` | the user the service runs as (root) |
| `--install` | pip install the engine on the hosts first |
| `--listen ADDRESS` | the address the server listens on there (by default the server's host: 127.0.0.1 answers only on that machine; 0.0.0.0 on every network, so give it a key) |
| `--state {started,restarted,stopped}` | — |
| `--out OUT` | playbook: write it here |
| `--yes` | run: do it (without: ansible-playbook --check --diff) |

</details>

<details><summary><code>hw</code> (عتاد): this computer's hardware: probe, affinity, compile, mlir, route, firmware, bios, sensors, vram, plan, bench, report (plans first; --run executes)</summary>

**`hw probe`**: the processor, instruction sets, NUMA, GPUs, toolchains

```
tawjih hw probe [options]
```

| Argument | What it does |
|---|---|
| `--deep` | ask numactl and hwloc too, if installed |
| `--save` | write hardware/profile.json |
| `--json` | — |

**`hw affinity`**: plan or run a command bound to cores and NUMA nodes

```
tawjih hw affinity [TARGET ...] [options]
```

| Argument | What it does |
|---|---|
| `[TARGET ...]` | -- COMMAND ... |
| `--name NAME` | the launcher's name |
| `--cores CORES` | logical CPUs, such as 0-3,8 |
| `--numa NUMA` | a NUMA node |
| `--bind-mem` | keep memory on that node too |
| `--prefer-numactl` | — |
| `--target-os {linux,windows}` | — |
| `--run` | run it (needs the policy's allow_hardware_control) |

**`hw compile SOURCE`**: compile a file's code side (or a source file), optionally with LLVM-MCA

```
tawjih hw compile SOURCE [options]
```

| Argument | What it does |
|---|---|
| `SOURCE` | a file REF or a source file |
| `--name NAME` | — |
| `--output OUTPUT` | — |
| `--toolchain {clang,gcc}` | — |
| `--compiler COMPILER` | — |
| `--march MARCH` | — |
| `--opt OPT` | — |
| `--flags FLAGS` | — |
| `--mca` | — |
| `--llvm-mca LLVM_MCA` | — |
| `--mcpu MCPU` | — |
| `--runtime RUNTIME` | — |
| `--run` | — |
| `--yes` | — |

**`hw mlir INPUT`**: lower MLIR and write a PJRT configuration

```
tawjih hw mlir INPUT [options]
```

| Argument | What it does |
|---|---|
| `INPUT` | — |
| `--name NAME` | — |
| `--pipeline {default,linalg-to-llvm,gpu,xla}` | — |
| `--passes PASSES` | — |
| `--target {cpu,cuda,rocm,tpu}` | — |
| `--pjrt-plugin PJRT_PLUGIN` | — |
| `--emit-llvm` | — |
| `--mlir-opt MLIR_OPT` | — |
| `--mlir-translate MLIR_TRANSLATE` | — |
| `--run` | — |

**`hw route REF`**: match a file to this hardware (flags, cores, GPU)

```
tawjih hw route REF [options]
```

| Argument | What it does |
|---|---|
| `REF` | — |
| `--profile PROFILE` | — |
| `--apply` | save it to hardware/routes.json and tag the file |
| `--yes` | — |

**`hw firmware`**: fwupd: list devices, check or apply updates

```
tawjih hw firmware {list,check,update} [options]
```

| Argument | What it does |
|---|---|
| `{list,check,update}` | — |
| `--run` | — |
| `--yes` | — |

**`hw bios`**: read the firmware (BIOS or UEFI, board, Secure Boot, TPM, boot entries) and explain it; never writes

```
tawjih hw bios [options]
```

| Argument | What it does |
|---|---|
| `--save` | write hardware/bios.json |
| `--json` | — |

**`hw sensors`**: temperatures, power and fans; GPUs through nvidia-smi

```
tawjih hw sensors [options]
```

| Argument | What it does |
|---|---|
| `--save` | write hardware/sensors.json |
| `--json` | — |

**`hw vram`**: GPU memory a model needs, and which GPUs here it fits on

```
tawjih hw vram [MODEL] [options]
```

| Argument | What it does |
|---|---|
| `[MODEL]` | an architecture file (arch) |
| `--params PARAMS` | or a parameter count, such as 7B |
| `--precision {fp32,bf16,fp16,fp8,int8,int4}` | — |
| `--kv-precision {fp32,bf16,fp16,fp8,int8}` | — |
| `--context CONTEXT` | tokens (4096, or the architecture's) |
| `--batch BATCH` | — |
| `--layers LAYERS` | — |
| `--kv-heads KV_HEADS` | — |
| `--head-dim HEAD_DIM` | — |
| `--train` | training with Adam (activations not included) |
| `--json` | — |

**`hw plan NAME`**: place a model on GPUs, a NUMA node and cores by a strategy; --save keeps it, --run starts a command that way

```
tawjih hw plan NAME [options]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `--arch MODEL` | an architecture file |
| `--params PARAMS` | or a parameter count, such as 7B |
| `--precision {fp32,bf16,fp16,fp8,int8,int4}` | — |
| `--kv-precision {fp32,bf16,fp16,fp8,int8}` | — |
| `--context CONTEXT` | tokens (4096, or the architecture's) |
| `--batch BATCH` | — |
| `--layers LAYERS` | — |
| `--kv-heads KV_HEADS` | — |
| `--head-dim HEAD_DIM` | — |
| `--train` | training with Adam (activations not included) |
| `--strategy {balanced,memory-priority,gpu-priority,performance-priority,energy-efficient,cpu-priority,manual}` | — |
| `--preserve-cores PRESERVE_CORES` | cores left to the system (1) |
| `--gpus GPUS` | manual: GPU indexes, such as 0,1 |
| `--cores CORES` | manual: cores, such as 0-7 |
| `--save` | write hardware/plans/NAME.json (and a launcher) |
| `--restore` | go back to the plan before the last --save or bench --approve |
| `--run` | — |
| `--json` | — |

**`hw bench NAME`**: measure a command under settings against the baseline; --approve keeps the winner's settings

```
tawjih hw bench NAME [options]
```

| Argument | What it does |
|---|---|
| `NAME` | — |
| `--try SPEC` | settings: cores=0-3 numa=0 gpus=0,1 threads=4 VAR=VALUE label=NAME (repeatable) |
| `--repeat REPEAT` | — |
| `--warmup WARMUP` | — |
| `--timeout TIMEOUT` | — |
| `--run` | — |
| `--approve RUN` | keep RUN's winner in hardware/plans/NAME.json |
| `--candidate CANDIDATE` | with --approve: this one instead |
| `--json` | — |

**`hw report`**: inventory, sensors, bench, plans or audit, as Markdown, CSV or JSON

```
tawjih hw report {inventory,sensors,bench,plans,audit} [options]
```

| Argument | What it does |
|---|---|
| `{inventory,sensors,bench,plans,audit}` | — |
| `--format {md,csv,json}` | — |
| `--output OUTPUT` | a file (else the screen) |
| `--run-id RUN_ID` | bench: this run (else the latest) |

</details>

<details><summary><code>agent</code> (وكيل): a bounded agent that plans, reads files and stages changes for review (never writes a file); run, list, show</summary>

```
tawjih agent {run,list,show} [GOAL] [options]
```

| Argument | What it does |
|---|---|
| `{run,list,show}` | — |
| `[GOAL]` | run: the goal; show: a run id |
| `--max-turns MAX_TURNS` | at most this many turns (never more than the policy's max_agent_turns) |
| `--execute` | ask the model (without it the run is only planned) |
| `--no-verify` | skip the verifier's check of what was staged |
| `--provider AGENT_BACKEND` | the provider (by default the project's) |
| `--agent-model AGENT_MODEL` | the model, if not the provider's |
| `--json` | — |

</details>

<details><summary><code>optimize</code> (تحسين): try other wordings of a file's instructions on cases with known answers and stage the better one for review; run, list, show, approve (اعتمد), reject (ارفض)</summary>

```
tawjih optimize {run,list,show,approve,اعتمد,reject,ارفض} [TARGET] [options]
```

| Argument | What it does |
|---|---|
| `{run,list,show,approve,اعتمد,reject,ارفض}` | — |
| `[TARGET]` | run: a file; show, approve, reject: a run id |
| `--cases CASES` | run: the cases, one JSON object a line (input, expect, match), as eval's |
| `--execute` | run: ask the model (without it only the plan) |
| `--propose PROPOSE` | run: rewrites to ask the model for (2) |
| `--candidate-file CANDIDATE_FILE` | run: a wording you wrote, to measure too (repeatable) |
| `--holdout HOLDOUT` | run: the share of cases held out to check the winner (0 to 0.5; 0.3) |
| `--seed SEED` | run: changes which cases are held out |
| `--provider OPT_BACKEND` | run: the provider (by default the project's) |
| `--opt-model OPT_MODEL` | run: the model, if not the provider's |
| `--judge JUDGE` | run: the model that grades cases with match judge |
| `--judge-backend JUDGE_BACKEND` | run: the judge's provider |
| `--max-calls MAX_CALLS` | run: stop before starting if it would make more model calls than this (200) |
| `--candidate CANDIDATE` | approve: this candidate, not the recommended one |
| `--json` | — |

</details>

<details><summary><code>report</code> (تقرير): reports from everything Tawjih has recorded: project, flow, deps, build, hardware, ai, errors, history, full, compare RUN RUN; events gives the unified records as JSON lines</summary>

```
tawjih report {project,flow,deps,build,hardware,ai,errors,history,full,compare,events} [REFS ...] [options]
```

| Argument | What it does |
|---|---|
| `{project,flow,deps,build,hardware,ai,errors,history,full,compare,events}` | — |
| `[REFS ...]` | compare: two runs |
| `--run RUN` | flow, errors, history, ai: one run (its id, a path's name for its last run, or last) |
| `--path PATH` | flow: only this path's runs |
| `--since SINCE` | only events from this date (YYYY-MM-DD) |
| `--days DAYS` | only the last DAYS days |
| `--only ONLY` | history, events: these kinds, such as run,eval,version |
| `--format {md,json,csv,html}` | — |
| `--output OUTPUT` | a file (else the screen) |

</details>

<details><summary><code>ctl</code> (تحكم): control a running run between its steps: pause, resume, stop (resumable), cancel, skip a step; resume also starts a stopped run again</summary>

```
tawjih ctl {pause,resume,stop,cancel,skip} RUN [STEP] [options]
```

| Argument | What it does |
|---|---|
| `{pause,resume,stop,cancel,skip}` | — |
| `RUN` | the run's id (tawjih ps), a path's name, or last |
| `[STEP]` | skip: the step (a file) |
| `--with OUTPUT` | skip: pass this on as the step's output |
| `--wait SECONDS` | wait until the run shows it (default 60 s) |
| `--yes` | cancel: yes |

</details>

<details><summary><code>ps</code> (حالة): every operation's state: runs (running, paused, stopped), jobs, servers, schedules</summary>

```
tawjih ps [options]
```

| Argument | What it does |
|---|---|
| `--days DAYS` | stopped and failed runs of the last DAYS (1) |
| `--json` | — |

</details>

<details><summary><code>assist</code> (مساعد): the assistant that comes with Tawjih: files, books and human language only; what it writes is staged</summary>

```
tawjih assist [[ACTION] MESSAGE ...] [options]
```

| Argument | What it does |
|---|---|
| `[[ACTION] MESSAGE ...]` | ACTION is chat (default), tool -- ARGS (one checked call: what A0 Lite's plugin runs), rules, install / uninstall (the A0 Lite plugin for this project) or history; words after chat, or without an action, are one message instead of a conversation |
| `--a0lite` | talk through Agent Zero Lite (Linux and macOS, pip install a0lite) instead of the built-in assistant |
| `--backend BACKEND` | provider for the built-in assistant (default: the project's) |
| `--model MODEL` | — |
| `--profile PROFILE` | what the assistant may do: reader, editor, researcher, full, or one in tawjih.assist.json (assist profiles lists them) |
| `--style STYLE` | the answers' style: structured, note, prose, research, report, steps, table, lesson, brief, or your own (tawjih styles); in a chat, /style NAME |
| `--format {text,md,json}` | how a styled answer is printed (text) |
| `--keep` | save every answer with its own id and topic (tawjih saved); in a chat, /keep [TOPIC] saves the last |
| `--rtl` | lay Arabic out for a terminal that does not (python-bidi and arabic-reshaper, if installed) |

</details>

<details><summary><code>a0</code> (a0lite): Agent Zero Lite's own commands in this project (Linux, macOS): a0 lists them; a0 goal ..., a0 model ...; names Tawjih also has stay apart</summary>

```
tawjih a0 [COMMAND ARGS ...]
```

| Argument | What it does |
|---|---|
| `[COMMAND ARGS ...]` | — |

</details>

<details><summary><code>judge</code> (حكم): a measured judge: a model grades or compares answers (verdicts unverified), and the judge is measured against your labels (agreement, kappa, position, length, its own answers)</summary>

```
tawjih judge {run,label,show,list} [FILE|NAME ...] [options]
```

| Argument | What it does |
|---|---|
| `{run,label,show,list}` | — |
| `[FILE\|NAME ...]` | — |
| `--judge MODEL` | run: the model that grades |
| `--judge-backend PROVIDER` | run: its provider (default: the project's) |
| `--name NAME` | run: the run's name |
| `--resume` | run: go on with the run of this --name: keep what has a verdict, judge again what has an answer only |
| `--tawjih` | run: Tawjih's assistant answers the questions that have no answer, then the judge grades them |
| `--backend PROVIDER` | run --tawjih: the assistant's provider |
| `--model MODEL` | run --tawjih: the assistant's model |
| `--html FILE` | show: one page |
| `--json` | show: the measures |
| `--arabic` | the report in Arabic |

</details>

<details><summary><code>task</code> (tasks, مهمة, مهام): the project's tasks: add, list, start, block, done, drop, reopen, note, set, show, report, rm</summary>

```
tawjih task {add,list,show,start,block,done,drop,reopen,note,set,report,rm} [ID|TITLE ...] [options]
```

| Argument | What it does |
|---|---|
| `{add,list,show,start,block,done,drop,reopen,note,set,report,rm}` | — |
| `[ID\|TITLE ...]` | add: the title; others: the task (T3 or 3), then a note or (set) a new title |
| `--ref REF` | a file the task concerns (repeat) |
| `--due DUE` | YYYY-MM-DD, +Nd, or none |
| `--priority {low,normal,high}` | — |
| `--tag TAG` | — |
| `--note NOTE` | a note with the change |
| `--status {todo,doing,blocked,done,dropped}` | list: only these |
| `--all` | list: closed too |
| `--json` | — |
| `--out OUT` | report: a file in the project |
| `--yes` | rm: yes, remove it |

</details>

<details><summary><code>research</code> (بحث): look things up outside this computer (the web, papers, a page, a DOI) with the policy's allow_web; sources are recorded; private files are never sent</summary>

```
tawjih research {web,papers,fetch,cite,list,show,items,open,deep,bring,drop,note} [QUERY|URL|DOI|ID ...] [options]
```

| Argument | What it does |
|---|---|
| `{web,papers,fetch,cite,list,show,items,open,deep,bring,drop,note}` | web, papers: search, and add what is found to the results list; items: the list (قائمة النتائج); open N (افتح), deep N --style S (تعمّق), bring N (اجلب: into the library, or --save REF), drop N (أزل), note N TEXT; list, show: the research records |
| `[QUERY\|URL\|DOI\|ID ...]` | — |
| `--engine {wikipedia,searxng,brave,tavily,exa}` | web: default the first set up of SEARXNG_URL, BRAVE_API_KEY, TAVILY_API_KEY, EXA_API_KEY, else Wikipedia |
| `--chain CHAIN` | web: engines to try in order, such as searxng,brave,tavily (within the policy's search_chain) |
| `--on-fail {stop,next,local}` | web: on a failure stop (default), next (the next engine, said), local (this computer's files only) |
| `--merge` | web: ask every engine of the chain; addresses found twice shown once |
| `--full` | web: each result's page too, fetched by Tawjih |
| `--extract {jina}` | web: fetch the pages through r.jina.ai (a third party; recorded) |
| `--lang LANG` | web with Wikipedia: its language (en, ar ...) |
| `--source {arxiv,crossref,openalex}` | papers: only these (repeat) |
| `--top TOP` | results (default 5) |
| `--max MAX` | fetch: characters shown (default 6000) |
| `--save REF` | stage the result for REF's reading side |
| `--style STYLE` | deep: the answer style (tawjih styles) |
| `--keep` | deep: save the answer with its own id (tawjih saved) |

</details>

<details><summary><code>mcpc</code> (موصل): Tawjih as a client of MCP servers (tawjih.mcp.json): list, tools, call; add and rm for a person; needs the policy's allow_mcp</summary>

```
tawjih mcpc {list,tools,call,add,rm} [NAME [TOOL] [key=value] ...] [options]
```

| Argument | What it does |
|---|---|
| `{list,tools,call,add,rm}` | — |
| `[NAME [TOOL] [key=value] ...]` | add: NAME -- COMMAND ARGS |
| `--args ARGS` | call: the arguments as one JSON object |
| `--tool TOOL` | add: a tool that may be called (repeat; default all) |
| `--max MAX` | call: characters shown |

</details>

<details><summary><code>memory</code> (ذاكرة): what the assistant (or you) remembers about the project: save, find, list, forget</summary>

```
tawjih memory {save,find,list,forget,consolidate} [TEXT|QUERY|ID ...] [options]
```

| Argument | What it does |
|---|---|
| `{save,find,list,forget,consolidate}` | — |
| `[TEXT\|QUERY\|ID ...]` | — |
| `--tag TAG` | — |
| `--top TOP` | — |
| `--force` | save: keep a memory that reads as passing |
| `--apply` | consolidate: merge near copies (a person's) |

</details>

<details><summary><code>query</code> (استعلام): passages of the library and reading sides that answer a question, with where they are; --answer asks the model to answer from them, citing them</summary>

```
tawjih query QUESTION [...] [options]
```

| Argument | What it does |
|---|---|
| `QUESTION [...]` | — |
| `--book BOOK` | only this deposited book |
| `--top TOP` | — |
| `--max MAX` | characters of each passage shown |
| `--answer` | — |
| `--backend BACKEND` | — |
| `--model MODEL` | — |

</details>

<details><summary><code>about</code> (عن): Tawjih's own documentation: the sections that answer a question about Tawjih (its commands, rules, files), with where they are</summary>

```
tawjih about [QUESTION ...] [options]
```

| Argument | What it does |
|---|---|
| `[QUESTION ...]` | — |
| `--top TOP` | sections shown (3) |
| `--max MAX` | characters of each section shown |

</details>

<details><summary><code>rules</code> (قواعد): standing rules for the assistant: the person adds and removes them; the assistant only proposes one, which waits for the person (accept, reject); a rule can be for one command or face (--scope)</summary>

```
tawjih rules [{list,add,rm,propose,pending,accept,reject,history}] [TEXT|N|ID ...] [options]
```

| Argument | What it does |
|---|---|
| `[{list,add,rm,propose,pending,accept,reject,history}]` | — |
| `[TEXT\|N\|ID ...]` | — |
| `--scope SCOPE` | only with this command (study, propose ...) or face (human, science); again for more |
| `--why WHY` | propose: why the rule helps |
| `--force` | add: keep a rule that reads as widening what the assistant may do (it still cannot) |
| `--top TOP` | history: how many |

</details>

<details><summary><code>study</code> (دراسة, ادرس): the assistant's skills for the human and science faces: analyze a paper, take out its laws, order them by need, turn them into files, match its examples (حلل، استخرج، رتب، حوّل، قابل)</summary>

```
tawjih study {analyze,laws,order,convert,examples,expr,libs,say,solve,حلل,استخرج,رتب,حول,حوّل,قابل,أمثلة,مكتبات,قل,احسب,استنتج} [SOURCE|TEXT ...] [options]
```

| Argument | What it does |
|---|---|
| `{analyze,laws,order,convert,examples,expr,libs,say,solve,حلل,استخرج,رتب,حول,حوّل,قابل,أمثلة,مكتبات,قل,احسب,استنتج}` | what to do; say takes a whole sentence |
| `[SOURCE\|TEXT ...]` | — |
| `--side SIDE` | human or science (default: science, else human) |
| `--book BOOK` | a deposited book |
| `--file FILE` | a document on disk (PDF with docling) |
| `--to {files,json,table,machine}` | convert: what to make |
| `--parent PARENT` | convert --to files: under this file |
| `--verify` | examples: check each against its law |
| `--ai` | laws and examples: ask the model too |
| `--for SYMBOL` | solve: the symbol to reach |
| `--given NAME=NUMBER` | solve: what is known, such as m=2 a=3 |
| `--light` | no spaCy or Stanza pipeline, even if installed |

</details>

<details><summary><code>styles</code> (قوالب): the assistant's answer styles: structured, note, prose, research, report, steps, table, lesson, brief, and your own; list, show, default</summary>

```
tawjih styles [{list,show,default}] [NAME ...] [options]
```

| Argument | What it does |
|---|---|
| `[{list,show,default}]` | — |
| `[NAME ...]` | — |
| `--json` | show: the style as JSON, to copy into your own |

</details>

<details><summary><code>saved</code> (محفوظات): saved answers, each with its own id and topic, apart from the files: list, show, export (md, html, json; docx, odt, pdf with Pandoc), bring into a face, link into the tree (the same id), rm</summary>

```
tawjih saved [{list,show,export,bring,link,rm}] [ID [FILE] ...] [options]
```

| Argument | What it does |
|---|---|
| `[{list,show,export,bring,link,rm}]` | — |
| `[ID [FILE] ...]` | — |
| `--to REF` | bring: the file |
| `--side SIDE` | bring: human or science (default) |
| `--parent REF` | link: under this file |
| `--format {text,md,json}` | show: how |
| `--rtl` | show: lay Arabic out for a terminal that does not (python-bidi) |

</details>

<details><summary><code>sci</code> (علوم): where a request sits: its stage (framing, grounding, doing), the registry's disciplines and branches, their links; correct it; the registry</summary>

```
tawjih sci [{locate,parts,fix,registry,rules}] [TEXT|ID ...] [options]
```

| Argument | What it does |
|---|---|
| `[{locate,parts,fix,registry,rules}]` | — |
| `[TEXT\|ID ...]` | — |
| `--json` | as JSON |
| `--linked` | parts: also the parts linked to it |
| `--part ID` | fix: the right parts (numbers from the registry) |
| `--stage N` | fix: the right stages (1, 2, 3) |
| `--check` | registry: check it, and read its rules' links (rules with none, see_also names not a rule) |

</details>

<details><summary><code>track</code> (متابعة): the control and development layer of a placed request: status of its elements, indicators, gates, changes (approved by a person), proposed improvements; the report</summary>

```
tawjih track RID [options]
```

| Argument | What it does |
|---|---|
| `RID` | the request (r-xxxxxx) |
| `--status E=STATUS` | planned, active, done, blocked, dropped |
| `--indicator NAME` | — |
| `--target TARGET` | — |
| `--actual ACTUAL` | — |
| `--unit UNIT` | — |
| `--gate NAME` | — |
| `--criterion CRITERION` | — |
| `--stage STAGE` | the stage a gate guards (1, 2, 3) |
| `--result RESULT` | pass, fail or pending |
| `--change EID` | — |
| `--what WHAT` | change: the element's new text |
| `--why WHY` | change: why |
| `--decide ('CID', 'approve\|reject')` | — |
| `--improve ('accept\|dismiss', 'DID')` | — |
| `--format {text,md}` | — |
| `--lang {ar,en}` | — |
| `--json` | — |

</details>

<details><summary><code>card</code> (بطاقة): concept cards: definition, laws and equations, assumptions, limitations, alternatives, references, prerequisites, worked cases; each claim with its evidence level, raised only by rules</summary>

```
tawjih card [{new,add,case,check,evidence,gaps,order,from,show,list,draft,drafts,accept,reject}] [ID|TEXT ...] [options]
```

| Argument | What it does |
|---|---|
| `[{new,add,case,check,evidence,gaps,order,from,show,list,draft,drafts,accept,reject}]` | — |
| `[ID\|TEXT ...]` | — |
| `--part PART` | new: the registry part (such as 06.01); list: only these |
| `--en EN` | new: the English name |
| `--parent PARENT` | new: the parent concept's card |
| `--def DEFINITION` | new: the definition |
| `--def-en DEF_EN` | new: the definition in English |
| `--source SOURCE` | where a claim comes from |
| `--equation EQUATION` | add law: NAME = EXPRESSION |
| `--law LAW` | case: the law (L1) |
| `--inputs INPUTS` | case: a=1,b=2 |
| `--expect EXPECT` | case: the number, or violates |
| `--tol TOL` | case: the tolerance |
| `--note NOTE` | case: a note |
| `--file FILE` | draft: a file's face (1.2) |
| `--side SIDE` | draft --file: human or science |
| `--book BOOK` | draft: a deposited book |
| `--doc DOC` | draft: a document on this computer |
| `--saved SAVED` | draft: a saved answer |
| `--text TEXT` | draft: text given here |
| `--ai` | draft: a model reads it, window by window |
| `--window WINDOW` | draft --ai: characters a window (2400) |
| `--overlap OVERLAP` | draft --ai: characters shared by two windows (300) |
| `--into INTO` | accept: a law into this card |
| `--all` | drafts: accepted and rejected too |
| `--format {text,md}` | — |
| `--lang {ar,en}` | — |
| `--json` | — |

</details>

<details><summary><code>weights</code> (أوزان): the envelope's weighted input and output system: a model trained from labeled examples that suggests a request's stage and parts, an element's kind and need, and the answer's style, measured against the rules</summary>

```
tawjih weights {train,eval,locate,element,show,export} [TEXT|DIR ...] [options]
```

| Argument | What it does |
|---|---|
| `{train,eval,locate,element,show,export}` | — |
| `[TEXT\|DIR ...]` | — |
| `--data FILE` | labeled examples (train), or requests to measure on (eval) |
| `--eval FILE` | train: measure on these and keep the numbers |
| `--out PATH` | train: write here (default sci/weights.json) |
| `--weights PATH` | use these weights, not the project's |
| `--json` | as JSON |
| `--with-mine` | export: also weights that learned from your own requests, cards and styles (their words are in them) |
| `--public` | train: the registry and labeled files only, not the project's requests, cards and styles |

</details>

<details><summary><code>calc</code> (احسب): the rules at work: find a request's rules, order them, and compute those Tawjih has the code for</summary>

```
tawjih calc [{list,show,run,match,plan,related,audit}] [RULE|NAME=VALUE|TEXT ...] [options]
```

| Argument | What it does |
|---|---|
| `[{list,show,run,match,plan,related,audit}]` | — |
| `[RULE\|NAME=VALUE\|TEXT ...]` | — |
| `--then RULE\|NAME=VALUE` | run: then this rule, given the last values |
| `--with RULE\|NAME=VALUE` | plan: also compute this rule with these inputs (again for another) |
| `--for NAME` | run: the value wanted (else every one it can) |
| `--top TOP` | match, plan: how many rules (default 3); related: how many linked (default 1) |
| `--math` | audit: the rules whose formula uses mathematics they do not name |
| `--hops HOPS` | related: how many links away (default 1) |
| `--all` | list: also the rules computed from their formulas |
| `--json` | as JSON |

</details>

<details><summary><code>route</code> (موجه): choose a file's provider (here or cloud) by its work, its privacy, the policy and the breakers; status, trip and reset the breakers</summary>

```
tawjih route {explain,status,trip,reset} [REF] [options]
```

| Argument | What it does |
|---|---|
| `{explain,status,trip,reset}` | — |
| `[REF]` | explain: a file; trip, reset: a provider (reset without one: all) |
| `--prefer {local,cloud}` | explain: prefer this tier (by default: local for light work, cloud for heavy) |
| `--cooldown COOLDOWN` | trip: seconds the breaker stays open (60) |
| `--apply` | explain: write the chosen provider as the file's model: |
| `--yes` | — |
| `--json` | — |

</details>

<details><summary><code>provider</code>: named providers (providers.json): address, model, key variable, retries, default, fallback chain, and a test call</summary>

```
tawjih provider {list,add,set,policy,rm,default,fallback,test,breaker} [NAME] [FALLBACK ...] [options]
```

| Argument | What it does |
|---|---|
| `{list,add,set,policy,rm,default,fallback,test,breaker}` | — |
| `[NAME]` | provider name (test: or all) |
| `[FALLBACK ...]` | fallback: the providers to try after NAME, in order (none clears the chain) |
| `--kind KIND` | dry, manual, ollama, openai (any OpenAI-compatible server), anthropic or gemini (Google) |
| `--base-url BASE_URL` | the server's address |
| `--model MODEL` | model (test: this model) |
| `--api-key-env VARIABLE` | the NAME of the environment variable holding the key; the key is never written to a file |
| `--timeout TIMEOUT` | seconds per call |
| `--retries RETRIES` | tries after the first, on a lost connection or a retry status |
| `--retry-status CODES` | HTTP statuses tried again (429,500,502,503,504) |
| `--backoff {exponential,fixed}` | — |
| `--backoff-seconds BACKOFF_SECONDS` | — |
| `--num-ctx TOKENS` | ollama: the context to load the model with; without it Ollama may cut a long prompt without an error (0 removes it) |
| `--option KEY=VALUE` | any setting the server takes, sent as it is (ollama: in options, e.g. temperature=0.2; openai and anthropic, gemini: in the request, e.g. top_p=0.9 or generationConfig={"temperature": 0.2}); an empty value removes it (repeatable) |
| `--think {on,off,auto}` | ollama: a thinking model (Qwen3 ...) thinks before it answers (on), or answers at once (off: faster, and its JSON comes clean); auto: the model's own default |
| `--structured {on,off,auto}` | ask the provider to hold a reply to the JSON shape the caller wants (ollama: format; openai-style: response_format, as vLLM and SGLang give with XGrammar); auto: ollama on, others off |
| `--rate N/UNIT` | at most N calls in each window, waited for instead of a 429: 60/min, 2/s, 1000/h, 10000/day (none removes it) |
| `--breaker FAILURES[/SECONDS]` | after FAILURES failed calls in a row (each after its retries) skip the provider for SECONDS (60), going to its fallback; one call is tried after that (0 removes it) |
| `--reset` | breaker: close the breaker of NAME, or all |
| `--json` | test: one JSON line |
| `--yes` | rm: also remove it from fallback chains |

</details>

<details><summary><code>policy</code>: the project's own limits (tawjih.policy.json); it only restricts</summary>

```
tawjih policy {show,set,reset} [options]
```

| Argument | What it does |
|---|---|
| `{show,set,reset}` | — |
| `--allow-code {true,false}` | — |
| `--allow-network {true,false,local}` | — |
| `--sandbox {true,false}` | — |
| `--human-approval {always,run,never}` | the least approval an MCP server may use |
| `--allow-hardware-control {true,false}` | — |
| `--allow-firmware-update {true,false}` | — |
| `--sandbox-isolation {process,strict,none}` | — |
| `--max-agent-turns MAX_AGENT_TURNS` | — |
| `--allow-web {true,false}` | tawjih research (and the assistant) may look things up outside this computer; sources are recorded |
| `--allow-mcp {true,false}` | tawjih mcpc may call the MCP servers in tawjih.mcp.json |
| `--search-chain a,b,c` | the web engines tawjih research may use, in order (searxng, brave, tavily, exa, wikipedia); "" for any |
| `--search-on-fail {stop,local,next}` | when an engine fails: stop, local (this computer's files only) or next (the next engine of the chain) |
| `--yes` | allow loosening a limit, or removing the file |

</details>

## 2. Statements: `do`

`tawjih do 'STATEMENTS' [--run] [--yes]`, in English or Arabic, separated by a new line, `/`, `;` or `؛`. Without `--run` they are only shown. The assistant may run them; each is checked as the command it becomes, and CANCEL, DELETE, GC, MERGE, ROLLBACK stay a person's.

| Statement | Command |
|---|---|
| `CREATE "title" [UNDER ref] [FROM template]` (أنشئ، تحت، من) | `new`, or `scaffold` from a template |
| `EDIT ref SIDE side [USING provider\|model] request...` (عدّل، جانب، بواسطة) | `edit`, staged for review unless `--yes`. Sides: HUMAN (بشري), MACHINE (آلي), CODE (كود), READING (قرائي), EXAMPLES (أمثلة) |
| `MOVE ref UNDER ref` / `COPY ref UNDER ref` (انقل، انسخ، تحت أو في) | `move` / `copy` |
| `MERGE b INTO a` (ادمج، في) | `merge a b`: b's human and reading sides go to a, and b is removed |
| `DELETE ref` (احذف) | `rm` |
| `CHECK [ref]` (افحص) | `check` |
| `GC` (نظّف) | `gc` |
| `PATH name statements` (مسار) | `path`: the rest is the path language, with `,` between its statements |
| `REPORT KIND [FOR path] [FROM run] [FORMAT f] [TO file]` (تقرير، عن، من، بصيغة، إلى) | `report`; see [Reports](#reports-report) |
| `PAUSE`, `RESUME`, `STOP`, `CANCEL`, `SKIP`, `ROLLBACK`, `RESTART`, `STATUS` (علّق، استأنف، أوقف، ألغِ، تجاوز، استرجع، أعد، حالة) | see [Controlling runs](#controlling-runs-ctl-ps---skip---from) |

Controlling runs, schedules, servers, jobs and releases:

| Statement | Command |
|---|---|
| `PAUSE [RUN] x` (علّق) / `RESUME [RUN] x` (استأنف) | `ctl pause x` / `ctl resume x` |
| `PAUSE SCHEDULE x` / `RESUME SCHEDULE x` (جدول) | `pause x` / `resume x` |
| `STOP [RUN] x` (أوقف) / `STOP SERVER x` (خادم) | `ctl stop x` / `server stop x` |
| `CANCEL [RUN] x` (ألغِ) / `CANCEL JOB x` (مهمة) / `CANCEL SCHEDULE x` | `ctl cancel x --yes` / `runtime cancel x` / `cancel x` |
| `SKIP step IN run [WITH "output"]` (تجاوز، في، مع) | `ctl skip run step [--with ...]` |
| `ROLLBACK FILE ref [TO n]` / `ROLLBACK RELEASE name` / `ROLLBACK PLAN name` (استرجع ملف، إصدار، خطة) | `revert ref [--version n]` / `release rollback name` / `hw plan name --restore` |
| `RESTART path FROM step [INPUT FROM run]` (أعد، من، مدخل) | `run path --from step --input-from last` |
| `STATUS` (حالة) | `ps` |

## 3. The path language

`tawjih produce NAME STATEMENTS` (or `PATH name ...` in `do`), with `,` between statements:

| Write | Meaning |
|---|---|
| `A TO B` | A's output goes to B |
| `A TO B AND C` | ... to both B and C (branching) |
| `B AND C TO D` | D receives both outputs (joining) |
| `A TO B IF word` | when A's output is JSON with that key: only when its value is true or non-empty; otherwise only when the output contains the word. `IF NOT word` for the opposite |
| `A TO B IF key = value` | when A's output is JSON whose `key` equals `value` (`true`, `false`, `null` and numbers compare as JSON; anything else as text). No JSON, or no such key: false |
| `A AMONG B C D` | A's output names one of them; only that one runs |
| `A AMONG B C D BY key` | A's output is JSON, and the value of `key` names the one that runs, exactly (its number, id, title or alias) |
| `A TO D THROUGH B C` | A → B → C → D |
| `A TO B IF word ELSE C` | B when the word holds, otherwise C (the same as adding `A TO C IF NOT word`) |
| `A LINK B` | B runs after A but does not receive its output (it receives the original request) |
| `A PASS B` | the same as `A TO B` |
| `A TO EACH B` | B runs once per item of the JSON list it receives (as `contract --each yes`, in this path only) |
| `A TO APPROVE B` | a person approves B's input before it runs (as `approve: before`, in this path only) |
| `A TO CALL other TO B` | the saved path `other` is spliced in: A feeds its first files, its last files feed B. It is read every time, so a change to it reaches every path that calls it |
| `B USING model` | B uses that model in this path (`--model` still wins) |
| `B RETRY 3 UNTIL word` | B is run again, told why, until its output meets the word (as for `IF`), at most 3 more times; `UNTIL NOT word` for the opposite. `RETRY n` alone sets the retries for a broken contract. `UNTIL key = value` waits for that value in a JSON output |
| `A PICK key TO B` | only the value of `key` in A's JSON output is passed on |
| `..., ITERATE 5 UNTIL status = pass` | a statement of its own: the whole path runs again on its own result, at most 5 rounds, until the result meets the condition (a word, `NOT` word, or `key = value`, as for `IF`). Without `UNTIL`, exactly 5 rounds |

## 4. The assistant's tool

The assistant (built in, or A0 Lite with Tawjih's plugin) has one tool, `tawjih`, whose `args` is a command line as a list, such as `["tree"]`. Tawjih checks it first: the command, each option, the action, the profile, private files. Never: `--allow-code`, `--apply`, `--backend`, `--drop`, `--editor`, `--execute`, `--model`, `--open`, `--out`, `--project`, `--provider`, `--raw`, `--run`, `--source`, `--yes`, `-o`, `-p`.

| Command | Options it may give | Actions |
|---|---|---|
| `tree` | `--branch` | — |
| `show` | `--type` | — |
| `read` | — | — |
| `search` | `--branch`, `--tag`, `--rank`, `--semantic`, `--hybrid`, `--top` | — |
| `glossary` | — | — |
| `status` | — | — |
| `log` | — | — |
| `check` | — | — |
| `library` | — | — |
| `stage` | `--show` | — |
| `report` | `--format`, `--since`, `--days`, `--only` | — |
| `ps` | — | — |
| `new` | `--parent`, `--level` | — |
| `rename` | — | — |
| `move` | `--to`, `--root`, `--position` | — |
| `copy` | `--to`, `--root`, `--branch`, `--title` | — |
| `import` | `--parent` | — |
| `deposit` | `--part` | — |
| `ingest` | `--deposit`, `--with` | — |
| `filter` | `--parent`, `--ask`, `--size` | — |
| `edit` | `--side`, `--ask`, `--stage` | — |
| `propose` | `--side`, `--text`, `--why`, `--replace`, `--with` | — |
| `task` | `--ref`, `--due`, `--priority`, `--tag`, `--note`, `--status`, `--all`, `--json` | add, list, show, start, block, done, drop, reopen, note, set, report |
| `review` | `--branch` | — |
| `refs` | — | — |
| `trace` | `--impact`, `--cost`, `--path` | — |
| `research` | `--engine`, `--lang`, `--source`, `--top`, `--max`, `--save`, `--style` | web, papers, fetch, cite, list, show, items, deep, bring, drop, note |
| `mcpc` | `--args`, `--max` | list, tools, call |
| `init` | — | — |
| `doctor` | `--fix` | — |
| `health` | `--local`, `--json` | — |
| `provider` | `--kind`, `--base-url`, `--model`, `--api-key-env`, `--timeout`, `--retries`, `--num-ctx`, `--json` | list, add, set, default, test, fallback |
| `schedule` | — | to list |
| `runtime` | — | list, jobs, status |
| `do` | `--run` | — |
| `memory` | `--tag`, `--top` | save, find, list, forget |
| `query` | `--book`, `--top`, `--max`, `--answer` | — |
| `release` | — | list, diff |
| `delegate` | `--profile` | — |
| `study` | `--side`, `--book`, `--to`, `--parent`, `--verify`, `--ai`, `--light`, `--for`, `--given` | analyze, laws, order, convert, examples, solve, expr, libs, say |
| `saved` | `--to`, `--side`, `--parent`, `--format` | list, show, bring, link |
| `calc` | `--then`, `--with`, `--for`, `--top`, `--all`, `--json` | list, show, run, match, plan |
| `about` | `--top`, `--max` | — |
| `rules` | `--scope`, `--why` | list, pending, propose |

Examples of what the model sends · أمثلة لما يرسله النموذج:

```
{"args": ["tree"]}
{"args": ["show", "1.2", "--type", "human"]}
{"args": ["search", "camels"]}
{"args": ["new", "Chapter 3", "--parent", "2"]}
{"args": ["move", "1.3", "--to", "2"]}
{"args": ["propose", "1.2", "--side", "human", "--text", "...", "--why", "clearer"]}
{"args": ["propose", "1.2", "--side", "human", "--replace", "old", "--with", "new"]}
{"args": ["task", "add", "Edit 1.2", "--ref", "1.2", "--due", "+3d"]}
{"args": ["research", "papers", "knowledge graphs"]}
{"args": ["query", "where are camels mentioned"]}
{"args": ["memory", "save", "the book uses Modern Standard Arabic"]}
{"args": ["do", "CREATE \"Notes\" UNDER 1", "--run"]}
{"args": ["delegate", "--profile", "reader", "list the late tasks"]}
```

Profiles (`tawjih assist --profile NAME`; your own in `tawjih.assist.json`):

| Profile | Allows | Denies |
|---|---|---|
| `full` | * | — |
| `reader` | tree, show, read, search, glossary, status, log, check, library, stage, report, ps, review, refs, trace, query, memory.find, memory.list, task.list, task.show, task.report, release.list, release.diff, health, schedule, runtime, provider.list, mcpc.list, research.list, research.show, research.items, saved.list, saved.show, calc, study.analyze, study.laws, study.order, study.examples, study.solve, study.expr, study.libs, study.say, rules.list, rules.pending, about | — |
| `editor` | tree, show, read, search, glossary, status, log, check, library, stage, report, ps, review, refs, trace, query, memory.find, memory.list, task.list, task.show, task.report, release.list, release.diff, health, schedule, runtime, provider.list, mcpc.list, research.list, research.show, research.items, saved.list, saved.show, calc, study.analyze, study.laws, study.order, study.examples, study.solve, study.expr, study.libs, study.say, rules.list, rules.pending, about, new, rename, move, copy, import, deposit, ingest, filter, edit, propose, task, memory, do, delegate, study, rules.propose, saved.bring, saved.link | — |
| `researcher` | tree, show, read, search, glossary, status, log, check, library, stage, report, ps, review, refs, trace, query, memory.find, memory.list, task.list, task.show, task.report, release.list, release.diff, health, schedule, runtime, provider.list, mcpc.list, research.list, research.show, research.items, saved.list, saved.show, calc, study.analyze, study.laws, study.order, study.examples, study.solve, study.expr, study.libs, study.say, rules.list, rules.pending, about, research, mcpc.tools, mcpc.call, memory, task, propose, delegate, study, rules.propose | — |

## 5. Agent Zero Lite's commands

`/NAME` inside A0 Lite; `tawjih a0 NAME ...` from Tawjih (Linux and macOS). With Tawjih's plugin on (`tawjih assist --a0lite`), Tawjih's commands are there too (section 1), and `/tawjih ANY COMMAND` (`/t`, `/توجيه`).

| Command | Other names | What it does | Also a Tawjih command? |
|---|---|---|---|
| `/acp` |  | Be an agent of the Agent Client Protocol on standard input and output; a client starts this | — |
| `/cleanup` |  | Delete old A0 Lite files such as chats: cleanup <days>, 7 by default | — |
| `/clear` | `/new` | Clear the screen and start a new chat | `new` (Tawjih's is `/t-new`) |
| `/compact` |  | Summarize the conversation to free context: compact [what to keep] | `compact` (Tawjih's is `/t-compact`) |
| `/context` |  | Show the context in use, or set its limits: context [<compact at> <limit>] | — |
| `/continue` |  | Go on with the conversation where it stopped | — |
| `/cwd` |  | Show the working directory, or move the session to another: cwd [path] | — |
| `/exit` | `/quit` | Exit A0 Lite | — |
| `/goal` |  | Keep the agent working on a goal: goal <text> [pause \| resume \| finish \| fail \| edit \| clear \| limit] | — |
| `/help` | `/?` | List commands | — |
| `/image` |  | Show the model an image file: image <path> | — |
| `/info` |  | Show what this A0 Lite is and what applies here: version, session, config roots, plugins, skills | — |
| `/init` |  | Custom config for this dir [shared] | `init` (Tawjih's is `/t-init`) |
| `/message` |  | Send the agent a message, also from outside the session: message <text> [--queue] | — |
| `/model` |  | Choose the model: model, or model <id> | — |
| `/params` |  | Parameters sent with every request: params, or params <path>=<value> ... | — |
| `/pause` |  | Pause the answer once its running tools are done; continue lets it go on | `pause` (Tawjih's is `/t-pause`) |
| `/pipe` |  | One steerable turn over JSON lines: --isolated [resume <id>] pipe | — |
| `/plugins` | `/plugin` | List plugins and turn them on or off [list \| on \| off \| check \| install \| update \| remove] | — |
| `/provider` |  | Choose the provider: provider, or provider <name> | `provider` (Tawjih's is `/t-provider`) |
| `/redraw` |  | Clear the screen and draw the chat again | — |
| `/reload` | `/restart` | Restart A0 Lite and load extensions again | — |
| `/resume` |  | Continue a saved chat: resume, or resume <id> [command to run in it] | `resume` (Tawjih's is `/t-resume`) |
| `/sessions` |  | List the running sessions | — |
| `/statusline` |  | Choose and order the items of the status line: statusline [<item> ...] | — |
| `/stop` |  | Interrupt the answer that is being made | — |
| `/tips` |  | List all tips | — |
| `/title` |  | Name this chat: title, or title <text> | — |
| `/transcript` |  | Show the whole conversation with tool calls and their results | — |
| `/trust` |  | Use this project's AGENTS.md, .a0lite and .agents/skills [off] | — |
| `/update` |  | Update A0 Lite, or set whether a start looks for updates [check \| -y \| on \| off] | — |
| `/wait` |  | Continue automatically after N minutes: wait <N>; wait 0 cancels | — |

## 6. Names both have

They are kept apart, never merged · تبقى منفصلة ولا تُدمج:

| Name | Tawjih's | Agent Zero Lite's |
|---|---|---|
| `compact` | `tawjih compact` · in A0 Lite `/t-compact` | `/compact` · from Tawjih `tawjih a0 compact` |
| `init` | `tawjih init` · in A0 Lite `/t-init` | `/init` · from Tawjih `tawjih a0 init` |
| `new` | `tawjih new` · in A0 Lite `/t-new` | `/new` · from Tawjih `tawjih a0 new` |
| `pause` | `tawjih pause` · in A0 Lite `/t-pause` | `/pause` · from Tawjih `tawjih a0 pause` |
| `provider` | `tawjih provider` · in A0 Lite `/t-provider` | `/provider` · from Tawjih `tawjih a0 provider` |
| `resume` | `tawjih resume` · in A0 Lite `/t-resume` | `/resume` · from Tawjih `tawjih a0 resume` |
