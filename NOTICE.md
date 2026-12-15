# Who made what is in this folder

| Folder | What it is | Who made it | License |
|---|---|---|---|
| `tawjih-ai-0.04.0/` | **Tawjih (توجيه)** 0.04.0, with `tawjih assist` | Mohammed Khalid Almodiny, Star Sky Readers Corporation — [github.com/AlmodinyMk/LLM-tawjih-Model-building](https://github.com/AlmodinyMk/LLM-tawjih-Model-building) | CC BY-NC-SA 4.0 (`tawjih-ai-0.04.0/LICENSE`) |
| `tawjih-0.20.0/` | **Tawjih (توجيه)** 0.20.0, as released (unchanged) | Mohammed Khalid Almodiny, Star Sky Readers Corporation — [github.com/AlmodinyMk/LLM-tawjih-Model-building](https://github.com/AlmodinyMk/LLM-tawjih-Model-building) | CC BY-NC-SA 4.0 (`tawjih-0.20.0/LICENSE`) |
| `a0lite/` | **Agent Zero Lite** 0.12.0, unchanged | Agent Zero, s.r.o. (pr@agent-zero.ai), the makers of the Agent Zero framework — [agent-zero.ai](https://agent-zero.ai), [github.com/agent0ai/a0lite](https://github.com/agent0ai/a0lite) | MIT (`a0lite/LICENSE`) |
| `tawjih-ai.py`, `update.py`, `tests/`, this file | what joins them | Mohammed Khalid Almodiny | CC BY-NC-SA 4.0 (`LICENSE`) |

Agent Zero Lite is copied here as its authors publish it on PyPI, without
changes. "Agent Zero Lite +" (in `tawjih-ai-0.04.0/tawjihlib/plus.py`) takes
ideas from Agent Zero 2.16 (MIT, Copyright (c) 2025 Agent Zero, s.r.o.,
https://github.com/agent0ai/agent-zero): memory, tool access per action,
time travel, the infection check, subordinate agents, the context doctor,
secrets masking, document query, behavior rules, scheduler catch-up, the
cleaner and the text editor. It is written anew for Tawjih; no code of Agent
Zero is copied. Tawjih changes it only from outside, through a plugin that
`tawjih assist` writes into A0 Lite's own folder for one project. Agent
Zero, s.r.o. has not reviewed or endorsed Tawjih AI.

The MIT license of Agent Zero Lite allows it to be copied and shipped with
other work, provided its copyright notice and license stay with it: they
are in `a0lite/LICENSE`. The CC BY-NC-SA 4.0 of Tawjih covers Tawjih and
the joining files, not Agent Zero Lite.
