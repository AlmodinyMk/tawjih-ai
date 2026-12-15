# Scripts DOX

## Purpose

- Scripts that write files of this repository from the program itself, so
  the files cannot drift from it.

## Ownership

- `make_commands.py` writes `COMMANDS.md` from Tawjih's parser, the
  assistant's allowlist and profiles, the statement and path tables of the
  README, and A0 Lite's `help` (Python 3.12+).

## Local Contracts

- A generated file is never edited by hand. Change its source, then run
  the script.
- A script reads the current Tawjih from `VERSIONS.json`, not a fixed path.

## Work Guidance

- After any change to commands, options, `ALLOW` or the profiles:
  `python scripts/make_commands.py`.

## Verification

- `python scripts/make_commands.py --check` exits 0.

## Child DOX Index

No child DOX files.
