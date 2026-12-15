# Tawjih AI · توجيه الذكي

**Tawjih AI 0.04.0 and Agent Zero Lite in one folder, with Tawjih 0.20.0 kept beside them as released:** all of Tawjih, with an
AI assistant for **managing the project's files**, **editing books**,
**writing in human language**, and tasks, reports, search, reviews and
references, setting up, and research advice on this computer and, when the
project's policy allows it, on the web and through MCP servers.

[العربية](readme_ar.md) · [Who made what](NOTICE.md) · [Tawjih](https://github.com/AlmodinyMk/LLM-tawjih-Model-building) · [Agent Zero Lite](https://github.com/agent0ai/a0lite)

## Who made it

- **Tawjih (توجيه)**, 0.04.0 in `tawjih-ai-0.04.0/` (with the assistant) and 0.20.0 in `tawjih-0.20.0/` (as released, unchanged): by **Mohammed Khalid Almodiny** (Star
  Sky Readers Corporation). Trees of three-sided knowledge files, paths
  across trees, evaluation, providers, model servers and more.
- **Agent Zero Lite**, in `a0lite/`: by **Agent Zero, s.r.o.**, the makers
  of the Agent Zero framework ([agent-zero.ai](https://agent-zero.ai)). A
  small terminal agent on Python's standard library alone, MIT licensed.
  Copied unchanged, and upgraded from its authors' releases.

## Start

No installation: Python 3.12 or newer (3.11 for Tawjih alone), nothing else.

```
git clone https://github.com/AlmodinyMk/tawjih-ai
cd my-books
python /path/to/tawjih-ai/tawjih-ai.py init           # a Tawjih project, once
python /path/to/tawjih-ai/tawjih-ai.py                # talk to the assistant
python /path/to/tawjih-ai/tawjih-ai.py "rewrite the opening of 1.2 more simply"
python /path/to/tawjih-ai/tawjih-ai.py tree           # any tawjih command
python /path/to/tawjih-ai/tawjih-ai.py stage --apply 1.2   # you apply what it staged
```

`tawjih-ai` (Linux, macOS) and `tawjih-ai.cmd` (Windows) do the same.

**The model.** The assistant needs a language model. With Agent Zero Lite,
the first run asks which provider (Ollama, LM Studio, llama.cpp on your
computer, or OpenAI, OpenRouter and others with a key). The built-in
assistant uses the project's Tawjih provider: `tawjih-ai.py provider add`.
No model is shipped in this folder.

## Two Tawjih versions, each in its own folder

Tawjih AI 0.04.0 is numbered in the repository only: it is not on PyPI
(there 0.04.0 would read as 0.4.0, older than 0.20.0, and `pip install -U`
would take you back to 0.20.0). Use it from this folder.

| Folder | Version | What it is |
|---|---|---|
| `tawjih-ai-0.04.0/` | 0.04.0, current | Tawjih with the assistant, tasks, research and MCP servers; what `tawjih-ai.py` runs |
| `tawjih-0.20.0/` | 0.20.0, kept | the release of 14 December 2026, unchanged; no assistant |

```
python tawjih-ai.py tree                    # 0.04.0
python tawjih-ai.py --tawjih 0.20.0 tree    # 0.20.0, as released
python tawjih-0.20.0/tawjih.py tree         # the same, directly
```

The two share a project's files: a project made with one opens with the
other. What 0.04.0 adds (tasks.json, tawjih.mcp.json, history/research/,
history/assistant/, the policy keys allow_web and allow_mcp) is new files
and keys; 0.20.0 does not read them, and refuses a policy file that has
the new keys, so leave those out of a project you still open with 0.20.0.
`update.py tawjih TAG` adds a newer release in a folder of its own and
never removes one.

## Which assistant, where

| | Linux, macOS (Python 3.12+) | Windows |
|---|---|---|
| The assistant | Agent Zero Lite with Tawjih's plugin | Tawjih's own, built in |
| Its tool | one: `tawjih`, a command Tawjih checks | the same |
| Its model | A0 Lite's providers | the project's Tawjih provider |
| Upgrades | `python update.py a0lite` (its authors' releases) | with Tawjih |

`--builtin` uses Tawjih's own assistant on any system. Agent Zero Lite does
not run on Windows itself (it uses Unix terminals and sockets); under WSL it
does, as on Linux.

## What the assistant may do

Its only tool runs a tawjih command that Tawjih checks first: reading
(`tree`, `show` of the human and science faces, `read`, `search`, `log`,
`library`, reports), managing files (`new`, `rename`, `move`, `copy`,
`import`), books (`deposit`, `ingest`, `filter`) and writing a human or
reading side, which is **staged** for you (`stage --show`, `stage --apply`).
It never sees the machine side or code, never runs a path, never gives
`--yes` or `--apply`, and never changes the policy, providers or hardware.
With Agent Zero Lite, its terminal and other tools are taken away while
Tawjih AI runs it; started on its own, A0 Lite is untouched.
Details: [tawjih-ai-0.04.0/README.md](tawjih-ai-0.04.0/README.md#the-assistant-that-comes-with-tawjih-assist).

## Outside this computer, and commands side by side

- **Research** (`tawjih-ai.py research web|papers|fetch|cite`) and **MCP
  servers** (`tawjih-ai.py mcpc list|tools|call`) work only after a person
  allows them in the project's policy:
  `tawjih-ai.py policy set --allow-web true --yes` and
  `tawjih-ai.py policy set --allow-mcp true --yes`. Every lookup is
  recorded with its sources in `history/research/`, and a query carrying
  text of a file tagged `private` is refused before it is sent. The
  assistant uses them through its one tool, so MCP reaches A0 Lite through
  Tawjih's name.
- **Tasks:** `tawjih-ai.py task add|list|done ...`.
- **Commands.** Inside A0 Lite, Tawjih's commands are `/tree`, `/task`,
  `/research` ..., and `/tawjih ANY` (`/t`); A0 Lite's own are
  `tawjih-ai.py a0 goal ...`, `a0 model`, `a0 transcript`. Names both have
  (`init`, `provider`, `pause`, `resume`, `compact`, `new`) are kept
  apart, not merged: `/t-init` is Tawjih's inside A0 Lite, `a0 init` is A0
  Lite's in Tawjih.

## Updating

```
python update.py check            # both parts, and whether they fit
python update.py a0lite           # the newest Agent Zero Lite from PyPI
python update.py a0lite 0.13.0    # ... or one version
python update.py tawjih v0.22.0   # a newer Tawjih, in a folder of its own
```

Each replaces only its own folder, and keeps the old one if the new one does
not fit (for example, if A0 Lite changes the plugin interface Tawjih uses).
`VERSIONS.json` says what is here.

## What was tested

CI runs on Linux, macOS and Windows. Tawjih's own tests run on Linux and
Windows, where Tawjih is supported; on macOS only the assistant's tests
(and the A0 Lite end-to-end test) run, because several of Tawjih's tests
read Linux system files or wait on local servers that macOS runners do
not serve in time. Tawjih itself is not verified on macOS.


Tawjih's own tests; `update.py check`; Agent Zero Lite 0.12.0 from this
folder against a stand-in model server (`tests/smoke_a0lite.py`): its only
tool was `tawjih`, `tree` ran, `run` was refused. Not tested with a real
model.

## License

Tawjih and the joining files: CC BY-NC-SA 4.0 ([LICENSE](LICENSE)). Agent
Zero Lite: MIT ([a0lite/LICENSE](a0lite/LICENSE)). See [NOTICE.md](NOTICE.md).
