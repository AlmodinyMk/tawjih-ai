# Commands of Tawjih AI · أوامر توجيه الذكي

Every command in one place: Tawjih's command line, its statement language (`do`) and path language, the assistant's one tool, and Agent Zero Lite's own commands. Made by `scripts/make_commands.py` from the programs themselves (Tawjih AI 0.04.0, Agent Zero Lite 0.12.0); do not edit it by hand.

كل الأوامر في مكان واحد: سطر أوامر توجيه، ولغة العبارات (`do`) ولغة المسارات، وأداة المساعد الوحيدة، وأوامر Agent Zero Lite نفسها. يُولَّد هذا الملف من البرامج نفسها بـ`scripts/make_commands.py`، فلا تعدّله يدوياً.

- [1. Tawjih's command line · سطر أوامر توجيه](#1-tawjihs-command-line)
- [2. Statements: `do` · لغة العبارات](#2-statements-do)
- [3. The path language · لغة المسارات](#3-the-path-language)
- [4. The assistant's tool · أداة المساعد](#4-the-assistants-tool)
- [5. Agent Zero Lite's commands · أوامر Agent Zero Lite](#5-agent-zero-lites-commands)
- [6. Names both have · الأسماء المشتركة](#6-names-both-have)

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
| `task` | `tasks`, `مهمة`, `مهام` | the project's tasks: add, list, start, block, done, drop, reopen, note, set, show, report, rm | add, list, show, start, block, done, drop, reopen, note, set, report, rm | add, list, show, start, block, done, drop, reopen, note, set, report | `/task` |
| `research` | `بحث` | look things up outside this computer (the web, papers, a page, a DOI) with the policy's allow_web; sources are recorded; private files are never sent | web, papers, fetch, cite, list, show | web, papers, fetch, cite, list, show | `/research` |
| `mcpc` | `موصل` | Tawjih as a client of MCP servers (tawjih.mcp.json): list, tools, call; add and rm for a person; needs the policy's allow_mcp | list, tools, call, add, rm | list, tools, call | `/mcpc` |
| `memory` | `ذاكرة` | what the assistant (or you) remembers about the project: save, find, list, forget | save, find, list, forget | save, find, list, forget | `/memory` |
| `query` | `استعلام` | passages of the library and reading sides that answer a question, with where they are; --answer asks the model to answer from them, citing them |  | yes | `/query` |
| `route` | `موجه` | choose a file's provider (here or cloud) by its work, its privacy, the policy and the breakers; status, trip and reset the breakers | explain, status, trip, reset | — | `/route` |
| `provider` |  | named providers (providers.json): address, model, key variable, retries, default, fallback chain, and a test call | list, add, set, policy, rm, default, fallback, test, breaker | list, add, set, default, test, fallback | `/t-provider` |
| `policy` |  | the project's own limits (tawjih.policy.json); it only restricts | show, set, reset | — | `/policy` |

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
| `search` | `--branch`, `--tag`, `--rank`, `--semantic`, `--top` | — |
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
| `research` | `--engine`, `--lang`, `--source`, `--top`, `--max`, `--save` | web, papers, fetch, cite, list, show |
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

Profiles (`tawjih assist --profile NAME`; your own in `tawjih.assist.json`):

| Profile | Allows | Denies |
|---|---|---|
| `full` | * | — |
| `reader` | tree, show, read, search, glossary, status, log, check, library, stage, report, ps, review, refs, trace, query, memory.find, memory.list, task.list, task.show, task.report, release.list, release.diff, health, schedule, runtime, provider.list, mcpc.list, research.list, research.show | — |
| `editor` | tree, show, read, search, glossary, status, log, check, library, stage, report, ps, review, refs, trace, query, memory.find, memory.list, task.list, task.show, task.report, release.list, release.diff, health, schedule, runtime, provider.list, mcpc.list, research.list, research.show, new, rename, move, copy, import, deposit, ingest, filter, edit, propose, task, memory, do, delegate | — |
| `researcher` | tree, show, read, search, glossary, status, log, check, library, stage, report, ps, review, refs, trace, query, memory.find, memory.list, task.list, task.show, task.report, release.list, release.diff, health, schedule, runtime, provider.list, mcpc.list, research.list, research.show, research, mcpc.tools, mcpc.call, memory, task, propose, delegate | — |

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
