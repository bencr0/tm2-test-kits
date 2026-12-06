# H12: Collaboration with the OpenTM2 project (owner decision)

Status: open (decision: QUESTIONS D1) | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: strategy option D; supports H01 (decomp access), H11, N13 and F9 | Effort: 5-9 h | Needs: the
owner's decision (QUESTIONS D1); best done after H13 (kits that ship a patch); a session drafts, only the owner sends

## Goal

Prepare a collaboration package that the owner can approve or reject in one reading:

- **what the TM2 PC mod could offer** OpenTM2: knowledge of the PC version's files and rules, car converters and a
  model writer, the texture-upscaling pipeline, FX ideas, bug reports and doc fixes;
- **what to ask in return:** read access to TM2-Decomp and its documents, its licence, and whether outside
  contributions are welcome;
- **a short draft message** for the owner to send, or not;
- **the licensing checks** behind every item.

No session contacts anyone. The owner sends, files or posts, if they choose to.

## Why this matters (what OpenTM2 gives us)

- **The best next read is behind the author.** OpenTM2 cites TM2-Decomp's documents (`CAR_STATS.md`, the AI notes,
  `RETAIL_BUGS.md`, the file formats) without shipping them; the decomp submodule is empty in the archives
  ([archive inventory](../ARCHIVE_INVENTORY.md), [H01](H01-decomp-and-psyz-survey.md),
  QUESTIONS [C3](../QUESTIONS.md)). One open question needs it directly: the fire-interval base is 80 in OpenTM2's
  formula (`docs/ARENA_LOADING.md:82`) and 300 in the PC exe ([pilot 02](../rosetta/02-ai-and-difficulty.md) F4).
- **OpenTM2 already values the PC version.** It adopts PC behaviour: machine-gun bullets "fly 25% farther ... as in the
  PC version" (`src/vplus/vplus.c:135-136`; `BALANCE_CHANGES.md:88`), the PC's Santa (`src/vplus/vplus.h:43`) and
  Warthog's trim (`docs/VANILLA_PLUS.md:35`). Its first-run setup reads the PC version for 108 arena textures at
  twice the size and for its menu art (`docs/FIRST_RUN_SETUP.md:22`, `:76-84`). Its PC reader works around three
  unknowns: it skips the `.TPC` pack header, accepts an unexplained TIM flag bit 4, and reads only one `.DPC`
  ([subsystem 07](../subsystems/07-assets-disc-uibuild.md)). The pilots solved part of that
  ([pilot 06](../rosetta/06-car-slots-and-car-files.md) F6, F7).
- **OpenTM2 wants a model tool.** Its skin guide says: "A converter from common 3D formats is planned; until then a
  new model needs a tool that writes the game's DMD format" (`assets/mods/skins/_TEMPLATE/GUIDE.txt:82`). The PC model
  file keeps the PlayStation model's header layout under another magic word (pilot 06 F6), and OpenTM2's own Santa
  converter copies the PC file's nodes as they are but rewrites its primitives into the PlayStation's form
  (`tools/art/santa.py:11-15`; [subsystem 07](../subsystems/07-assets-disc-uibuild.md)). So the mod's converters are
  close to that tool, not the same thing.
- **It is cheap and helps under every strategy option** ([STRATEGY.md, option D](../STRATEGY.md#option-d-collaborate-with-the-opentm2-author)).

## Inputs to read first

1. [STRATEGY.md](../STRATEGY.md): option D, [licensing and distribution](../STRATEGY.md#licensing-and-distribution),
   gate 3 and decision points 4-5.
2. [QUESTIONS.md](../QUESTIONS.md): D1 (this decision), D2 (the kits), C3 (the decomp), A2 (what stays public).
3. [FEATURE_GAPS.md](../FEATURE_GAPS.md), section 2, "What the owner could bring to OpenTM2".
4. The pilots that hold the offer's facts: [06](../rosetta/06-car-slots-and-car-files.md) F6, F7 (model and texture
   containers); [04](../rosetta/04-levels-and-routes.md) (the same `TERRAIN` files); [02](../rosetta/02-ai-and-difficulty.md)
   F3, F4, F13 (the difficulty percentage, the fire interval, no visibility throttle);
   [03](../rosetta/03-weapons-and-specials.md) F1, F12 (60 Hz ticks, bullet life); [09](../rosetta/09-audio-and-music.md)
   F10 (the sound bank layout).
5. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md), section 14 (the PC version as OpenTM2 understands it).
6. Subsystem notes [01](../subsystems/01-build-release-updater.md) (licence, updater), [07](../subsystems/07-assets-disc-uibuild.md)
   (OpenTM2's PC reader and its open questions) and [17](../subsystems/17-windows-release-binary.md) (release
   binaries: decomp commit, checksums, signing).
7. The upstream items in the subsystem checklists: [01](../subsystems/01-build-release-updater.md) (last item),
   [06](../subsystems/06-audio-video-input.md) ("Small defects", last item), [08](../subsystems/08-ui-options.md)
   (doc drifts), [13](../subsystems/13-master-server-ranked.md) (Juggernaut tag, save order),
   [15](../subsystems/15-mods-system.md) (stale docs, converter question), [17](../subsystems/17-windows-release-binary.md)
   (decomp commit, checksums, art licence), and the drift notes in [03](../subsystems/03-hybrid-decomp.md),
   [10](../subsystems/10-vplus-fixes-balance-ai.md), [11](../subsystems/11-vplus-features-routes-hud.md) and
   [14](../subsystems/14-profiles-feats.md).
8. The OpenTM2 source: `LICENSE`; `README.md:1-8`, `:90-106`; `assets/fonts/Flexure-NOTICE.txt`;
   `assets/art/CREDITS.txt`; `CMakeLists.txt:20`, `:47-48`; `.github/ISSUE_TEMPLATE/` (`bug_report.yml`, `idea.yml`,
   `config.yml`): the project's own report forms.
9. [H11](H11-port-pc-mod-features-to-opentm2.md)'s feature map if it exists, and [H13](H13-distribution-without-game-files.md)'s
   status.

## Prerequisites and setup

- **The owner's answer to QUESTIONS [D1](../QUESTIONS.md#d1-contact-the-opentm2-author):** draft a message, not now, or
  no. If no, stop and record it.
- **H13 first, strongly recommended.** The public test kits ship a modified game exe; OpenTM2 ships no game files
  (`LICENSE:28-30`; `README.md:14`). A proposal is easier when both follow the same practice (STRATEGY, gate 3).
- **What may be shared** is the owner's call: the PC findings, the bug reports, the fact that the mod's features exist,
  a link to the public research folder (QUESTIONS A2). Record the answer.
- **Web checks:** reading OpenTM2's newest release page and changelog is a read-only web check; do it only with the
  owner's go-ahead (STRATEGY, "How to measure").
- **No contact by a session:** no issues, pull requests, Discord posts or emails
  ([handoff rules](README.md#rules-for-every-handoff)).

## Checklist

### Phase 1: gate and freshness

- [ ] Record the owner's answer to D1 and the list of what may be shared.
- [ ] With the owner's go-ahead, note OpenTM2's newest release tag and read its `BALANCE_CHANGES.md` entries since
      v1.1.11. Re-check every OpenTM2 claim in the package against that release.

### Phase 2: the offer

- [ ] **PC file formats.** Write a short format note from the pilots, as the mod's own findings: model files "DCPM",
      version `0x43`, the PlayStation "DXSP" header layout, base address at `+0xC`, each pointer relocated in place
      from that base; texture files "TCPM", version `0x43`, count at `+0xC` ([pilot 06](../rosetta/06-car-slots-and-car-files.md)
      F6, F7). Say what is still open: the other fields of the 16-byte `.TPC` header and the meaning of flag bit 4.
      Facts only, no game data.
- [ ] **PC-version findings OpenTM2 may want.** The difficulty's speed and handling percentage, 75/120/140 per
      difficulty ([pilot 02](../rosetta/02-ai-and-difficulty.md) F3; found in the PC exe and not in OpenTM2, but
      whether the PlayStation game has it too is unknown, so never call it PC-only); timers counted in 60 Hz ticks,
      three per PlayStation frame ([pilot 03](../rosetta/03-weapons-and-specials.md) F1); no "can't be seen" AI throttle
      (pilot 02 F13); a computer car's bullet lives 20 frames on the PC, where OpenTM2's longer gun range gives it 19
      (a player's 15 already matches OpenTM2's; pilot 03 F12, `docs/VANILLA_PLUS.md:62`). Offer one open difference as
      a question, not a rule: Holland's teleporter landing height, 544 in the PC exe against 520 in OpenTM2's
      `clone_arena.py`, either a PC change or a slip in that script ([pilot 04](../rosetta/04-levels-and-routes.md)
      F9). Mark each as a static finding, not yet checked in game.
- [ ] **Model tools.** With Session B, list which converter code is the owner's to offer (its own code, its
      dependencies, their licences). Describe a model writer for the game's model layout: the PlayStation "DXSP"
      header, whose layout the PC "DCPM" header keeps (pilot 06 F6), and primitives in the PlayStation's own form, which
      differ from the PC's (OpenTM2 rewrites the PC's billboard primitives into a 36-byte form,
      `tools/art/santa.py:11-15`). Offer it as code each player runs on their own files, for OpenTM2's planned converter
      (`assets/mods/skins/_TEMPLATE/GUIDE.txt:82`).
- [ ] **Texture pipeline.** Describe the Real-ESRGAN upscaling pipeline for OpenTM2's 208 HD texture slots
      (`src/vplus/hd_textures.c:1-13`; patch psyz-19). The pipeline only: the upscaled banks are made from the game's
      files and cannot be shared. Check the licences of Real-ESRGAN's code and of the model weights used.
- [ ] **FX ideas.** From H11's map, or from FEATURE_GAPS section 2: the lighting and colour features as switchable
      options with an Original default, and the name tags' occlusion test and away state. Screenshots only with the
      owner's approval, and few.
- [ ] **Methods.** The black-box test method (SendInput keys, read-only memory reads, screenshots) and the offline level
      renderer, which could help OpenTM2's arena modders.

### Phase 3: the ask

- [ ] Write the questions, most valuable first:
  1. read access to TM2-Decomp and under what licence; in particular `CAR_STATS.md`, the AI notes, `RETAIL_BUGS.md`,
     `SIXTEEN_CARS.md` and the file-format notes;
  2. whether outside contributions, including ones written with AI help, are welcome, and where (issues, pull
     requests, the Discord linked from `README.md:4`);
  3. one concrete question: the PlayStation fire-interval base (80 in `docs/ARENA_LOADING.md:82`, 300 in the PC exe);
  4. the `.TPC` header and flag bit 4, if the author knows them;
  5. whether release checksums or signatures are planned (the updater installs the newest release unchecked:
     `src/runtime/update.c:157-165`; [subsystem 17](../subsystems/17-windows-release-binary.md));
  6. the licence of the hand-drawn art (`LICENSE:39` calls all of `assets/art` game-icons.net icons under CC BY 3.0;
     `assets/art/CREDITS.txt:14-21` lists hand-drawn pictures with no licence).

### Phase 4: upstream reports

- [ ] Collect the bug reports and doc fixes from the subsystem checklists listed under "Inputs". Check each against the
      newest release and drop what upstream has fixed. One line each: `path:line`, what is wrong, a suggested fix.
- [ ] Shape each like OpenTM2's own forms ask (`.github/ISSUE_TEMPLATE/bug_report.yml` requires a log for bugs). Do not
      file them.

### Phase 5: licensing checks

- [ ] **For each item offered:** who owns it, the licence it would carry (a contribution to OpenTM2 becomes MIT), the
      third-party parts inside it, and whether game-derived data could leak. Never offered: converted vehicles (Head-On,
      Harbor City and Rogue Trip cars belong to their owners), upscaled texture banks, level renders, music or sound
      rips, game files.
- [ ] **For each item taken from OpenTM2:** keep the copyright and permission notice (`LICENSE:12-13`) and credit "from
      OpenTM2 by Tokatta007, MIT". The MIT covers OpenTM2's own code only (`LICENSE:25-26`): not the TM2-Decomp source
      quoted in `decomp/patches/0001-port-hooks.patch`, not third-party code, not the Flexure atlas, which may be used
      only in OpenTM2 and its derivatives while they stay free (`assets/fonts/Flexure-NOTICE.txt:4-14`). PSY-Z's core
      is MPL-2.0 (`CMakeLists.txt:20`).
- [ ] **The mod's own kits:** if H13 is not done, say so plainly in the package for the owner.

### Phase 6: the draft and the hand-over

- [ ] Write the outreach draft (skeleton below): short, friendly, plain English; the offer first, then at most two or
      three asks; placeholders for the owner's name and contact; no personal details; a link to the public research
      folder only if the owner agrees. Keep the bracketed line about the kits only if H13 is done; otherwise drop it.
- [ ] Give the package to the owner. Record the decision in the QUESTIONS answers log (D1). Never send anything.

## Deliverables

- `research/opentm2-v1.1.11/collaboration/OFFER_AND_ASK.md`: the offer with evidence links, the prioritised ask, and the
  licensing table (item, owner, licence, third-party parts, game-data risk).
- `research/opentm2-v1.1.11/collaboration/UPSTREAM_REPORTS.md`: the verified reports, one per line, ready for the owner
  to file.
- `research/opentm2-v1.1.11/collaboration/OUTREACH_DRAFT.md`: the draft, under 250 words. If the owner prefers it
  private (QUESTIONS A2), write it where the owner says instead. A skeleton to start from:

```text
Subject: Findings from the 1997 PC version of Twisted Metal 2, for OpenTM2

Hi,

I work on a mod of the 1997 Windows version of Twisted Metal 2. OpenTM2 has been a great
map of the game for us: the PlayStation code's structures turned up again in the PC exe,
so your notes saved us a lot of work. Thank you; we credit OpenTM2 wherever we use it.

Things we could share, if they are useful to you:
- the PC version's model and texture containers (headers and relocation);
- PC rules your notes do not cover, such as the difficulty's speed and handling percentage (75/120/140);
- our car converters (they write the PC's model files), as a start for your planned 3D converter;
- a short list of bug reports and doc fixes from reading v1.1.11.

Two questions, if you have a moment:
1. Could we read TM2-Decomp's documents (CAR_STATS.md, the AI notes, RETAIL_BUGS.md),
   and under what licence?
2. Are outside contributions welcome, including ones written with AI help, and where
   should they go?

[Our test kits now ship a patch for the player's own exe, never game files.]

<the owner's name or handle>
```

- Updates: the QUESTIONS answers log (D1), the README index status, the progress log below.

## Acceptance criteria

- The owner can approve or reject the package in one reading.
- Every offered fact links to its pilot or note and is marked as a static (desk) finding where it is one.
- Every OpenTM2 claim has a `path:line` that holds in the newest release, and every upstream report was re-checked
  against it.
- The draft contains no personal details, promises only what the owner approved, and offers code and knowledge only:
  never game files, converted third-party cars, upscaled banks or rips.
- Nothing was sent, filed or posted by a session.

## Pitfalls

- **Outward-facing steps are the owner's.** A session never opens an issue, a pull request, a Discord message or an
  email ([handoff rules](README.md#rules-for-every-handoff)).
- **Stale facts.** OpenTM2 ships new versions almost daily (23 versions in the 15 days to v1.1.11, two on
  2026-12-04); a bug found in v1.1.11 may be fixed already.
- **Offering what is not the owner's.** Converter code may embed third-party code; converted vehicles belong to other
  companies; Real-ESRGAN's weights have their own licence; FX Studio bundles third-party shaders with their own
  licences.
- **The kits.** A modified game exe in public kits sits awkwardly next to OpenTM2's practice; be honest about it if H13
  is not done.
- **Contributions become MIT.** Tell the owner before offering any code.
- **No guesses in the message.** The strategy infers that OpenTM2 is written with an AI coding assistant; that is an
  inference and has no place in the message.
- **Names.** Do not name OpenTM2's community members from its credits or code comments; write "OpenTM2's contributors".
  The owner signs the message; the draft carries no name.
- **Overclaiming.** The pilots are static disassemblies; only the car stats pilot was done firsthand, and none is yet
  confirmed in game. Say so.

## Progress log

