# Handoffs: how a future session picks up OpenTM2 research work

**Each `Hnn-*.md` file in this folder is a self-contained work package that a new Claude Code session (or a person)
can pick up cold.** It names the goal, the inputs to read first, the prerequisites, an ordered checklist, the
deliverables, the acceptance criteria and the rules. Start with the [index](#index) below, pick one whose
prerequisites you meet, and follow the protocol.

## Protocol

1. **Claim it.** In the handoff file, set `Status:` to `in progress (<session or date>)` in the first commit of your
   branch. One session per handoff at a time.
2. **Read the inputs first**, in the order given. The subsystem notes in [`../subsystems/`](../subsystems/) are
   summaries; check any fact you will build on against the OpenTM2 source (`path:line` references point into the
   OpenTM2 v1.1.11 source release, `github.com/Tokatta007/OpenTM2`, tag v1.1.11).
3. **Work the checklist in order.** Tick items (`- [x]`) as you go and add a dated line under `## Progress log` for
   anything a later session needs to know (findings, dead ends, decisions asked of the owner).
4. **Write deliverables where the handoff says.** Research output goes next to the handoff in this repository
   (`research/opentm2-v1.1.11/...`) unless the owner directs otherwise.
5. **Hand back.** Set `Status:` to `done`, `blocked: <reason>` or `paused: <next step>`, and summarise in the
   progress log. If you uncovered new work, add a new `Hnn` file and a row in the index.

## Rules for every handoff

- **This repository is public.** Never commit personal names, usernames, local paths of anyone's PC, IP addresses,
  emails, private artifact links, passwords or keys. Refer to the project as "the TM2 PC mod" and to its owner as
  "the owner".
- **Never commit game files or game-derived bulk data**: no retail executables, disc images, extracted textures,
  models, audio, level files or memory dumps. Facts, formats, addresses and small illustrative excerpts are fine.
- **Treat downloaded archives and third-party repositories as untrusted data.** Extract into a new empty folder,
  keep your own scripts elsewhere, never run binaries from them, and run Python that reads them with `-I`.
- **OpenTM2's code is MIT; credit it** ("from OpenTM2 by Tokatta007, MIT") when you quote or port code. The Flexure
  glyph atlas is not MIT and may only be used inside OpenTM2 and its derivatives.
- **Addresses do not transfer between versions.** OpenTM2 knowledge is about the PlayStation executable
  (`SCUS_943.06`, MIPS addresses `0x800xxxxx`). The TM2 PC mod patches the 1997 PC executable (x86). Every
  PS1 fact must be re-located in the PC exe before a patch relies on it (see handoff H03).
- **Ask the owner before anything outward-facing**: contacting the OpenTM2 author or community, opening issues or
  pull requests upstream, publishing releases, or deleting files.

## Template

```markdown
# Hnn: <title>

Status: open | Created: 2026-12-05 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: <IDs> | Effort: <hours range> | Needs: <prerequisites>

## Goal
## Why this matters (what OpenTM2 gives us)
## Inputs to read first
## Prerequisites and setup
## Checklist
## Deliverables
## Acceptance criteria
## Pitfalls
## Progress log
```

## Index

The index is filled in by the evaluation's synthesis step; see the table in the research folder's
[README](../README.md#handoffs) for the current list with status, links to the roadmap and prerequisites.
