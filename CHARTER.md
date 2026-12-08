# Charter: a functional EUV design system

## Goal

A design toolchain for EUV lithography scanners: enter a set of requirements, get a machine
design whose error budgets meet them, with every number traceable to a source or labelled as
hypothetical, and re-run every check from one command.

## Definition of done

The system is functional when all six of these hold.

1. **Requirements in.** A requirement set can be entered without editing an analysis file.
   Each requirement has an id, a metric, a statistic, a limit with units and a source.
2. **Design out.** The toolchain produces a machine design for that requirement set: the
   design is generated from parameters, not drawn by hand.
3. **Budgets close.** The error budgets of the design meet every requirement, the margin is
   reported, and the design gate passes.
4. **Traceable.** Every requirement, budget input and design parameter is either sourced,
   with the verification level of the source, or labelled hypothetical.
5. **Verified.** One command re-runs the checks on the delivered files and writes a status
   register. The checks cover the budget engine, the training environment, the knowledge
   base, the integrity of the files and the design gate.
6. **Robust.** The design has been exercised in the fault-injecting plant: it can be
   diagnosed, held in spec under drift and maintained, and what the plant shows feeds back
   into the design.

## Where the project stands (2026-12-05)

| # | Criterion | State |
| --- | --- | --- |
| 1 | Requirements in | Partly. Six requirements are gated, but they are defined inside the budget files, and no requirement set exists that is independent of the analysis. |
| 2 | Design out | No. There is one design point, set by hand in `euvds/model/params.py`. |
| 3 | Budgets close | No. Three of the six requirements fail at the delivered design point. |
| 4 | Traceable | Yes, for what exists. 116 knowledge entries carry a source and a verification level; every budget prior is labelled. |
| 5 | Verified | Yes. One entry point runs 105 self-checks, the knowledge validation, the file integrity check, the import check and the design gate. |
| 6 | Robust | Partly. The plant trains diagnosis, experiment design, production and design review on the delivered design, but it is not generated from the design point. |

`docs/GAP_ANALYSIS.md` says what is missing and `docs/ROADMAP.md` in which order to build it.

Update of the same day, after the research merge: the knowledge base holds 3006 entries from 679
sources (`docs/KNOWLEDGE_MERGE_REPORT.md`), and `euvds/tasks` turns the knowledge base and the
project's own models into a corpus of 71,229 verifiable tasks (`docs/TASK_FRAMEWORK.md`).  The
table above describes the state before that work; the design point and its gate are unchanged.

Second update, after the later research rounds and the corpus rebuild of 2026-12-06: the
knowledge base holds 7,421 entries from 1,624 sources, and `euvds/tasks` turns them and the project's
own models into a corpus of 175,103 verifiable tasks, 106,997 of them questions of their own
(`docs/TASK_FRAMEWORK.md`).  The table above still describes the design system, which the
research did not change: the design point, its budgets and its gate are as they were.

## Scope

In scope: the scanner itself (source, illuminator, projection optics, reticle and wafer
stages, enclosure) at the level of geometry, error budgets and control; the software that
computes and verifies them; the knowledge that constrains them.

Out of scope: process technology (resist, masks, optical proximity correction), the wafer
fab, cost of ownership, and any statement about a real manufacturer's machine. Nothing in
the project is ASML data. The priors, the fault magnitudes, the sensor noises and the
production limits are hypothetical and labelled as such.

## Principles

1. **A number without a source is an assumption, and says so.** Every knowledge entry names
   its source and how far that source was verified: page-opened, search-index-text,
   snippet-only or inference. Every budget prior is labelled hypothetical.
2. **Verification is part of the deliverable.** A result is delivered with the check that
   reproduces it. The checks are deterministic and run from one command.
3. **The delivered design is not changed silently.** The model, the renders, the budgets and
   the results are files of record with checksums. A change is a new design point or an
   explicit update of the sums.
4. **The gate is honest.** It reports what the budget engine decided. It does not pass a
   design that misses a requirement, and it does not hide a published value the model
   contradicts.
5. **Limits are documented next to the results.** Every document says what the model does
   not cover: one chief ray, no stage dynamics, hypothetical priors.
