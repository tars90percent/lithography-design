# Task framework

How the EUV design system turns what it knows and what it can compute into verifiable tasks in
the Harbor format.  The generator is `euvds/tasks`; this file says what a task is, where the
tasks come from, how an answer is graded, what was and was not verified here, and how many tasks
the delivered corpus holds.  The knowledge entries the tasks are built from are defined in
`docs/KNOWLEDGE_SCHEMA.md`.

## 1. What a task is

A task is a question with an answer that a machine checks.  It is a directory in the Harbor
layout:

    <task>/instruction.md      the question and the answer format
    <task>/task.toml           name, metadata, environment, verifier, artifacts
    <task>/solution/solve.sh   the reference solution: writes the answer file
    <task>/tests/Dockerfile    the verifier image of this task
    <task>/tests/test.sh       runs the grader and writes the reward
    <task>/tests/expected.json what the answer is graded against

The agent writes one JSON object to `/workspace/answer.json`.  Nothing else passes from the
agent to the verifier: `artifacts` in `task.toml` declares that one file, and the verifier
runs in its own environment (`environment_mode = "separate"`), so the expected answer is baked
into the verifier image and never enters the agent's environment.  Both environments run with
`network_mode = "no-network"`.  There is no `environment/` directory: the agent environment
is a prebuilt image named in `[environment].docker_image`.

The reward is a number in [0, 1], written by `tests/test.sh` to `/logs/verifier/reward.txt`
and `/logs/verifier/reward.json`; the per-key detail goes to `details.json`.

## 2. Three kinds of task

| kind | where it comes from | book | how the answer is checked |
| --- | --- | --- | --- |
| knowledge | an entry of the knowledge base | closed (`fault.range` and `fault.repair` open) | stored answer, rubric, or the formula recomputed |
| engine | the workspace's own code: error budgets, illuminator plant, document review, drawn optical path | open | the grader runs the code on the case of the task |
| rig | a physical system described by a rig card | either | the measurement of the rig, or of the emulator named in the card |

A knowledge task asks for something the entry actually states: the value of a parameter, the
units it is expressed in, the conditions under which it holds, the source that publishes it, the
steps of a procedure in order, the inputs and outputs of a procedure, the function or interfaces
of a component, the cause, symptom, detection or mitigation of a failure mode, the variables of
a formula.  An equation task (`equation.apply`, `equation.solve`) is a knowledge task: it
comes from an equation of the knowledge base and is verified by recomputing the formula, not by
running a model of the machine.

An engine task carries the case, not the answer.  The record holds, for example, the budget, the
metric and the random seed, or the fault class and its magnitude; `tests/expected.json` holds
the same case, and the grader runs the engine, so a change of the model changes the expected
answer with it and no task is graded against a stale number.

A rig task is the declared exception to the rule that a task is graded against a stored answer.
The answer is a configuration of a physical system; the task record carries a rig card that
specifies the exact configuration of that system: hardware, software, environment, calibration,
state, procedure, response, measurement uncertainty, acceptance, safety and data format.  The
grader sends the configuration to the rig named in the card (`EUVDS_RIG_CMD`) or, when no rig
is connected, to the emulator named in the card, and labels the result as emulated.

## 3. Where the tasks come from

Every knowledge entry gives rise to the forms that its kind and its fields support, so that the
ground truth of a task is always something the entry states.  Each form names the depth of
reasoning it asks for (recall, comprehension, application, analysis, synthesis) and a difficulty
from 1 to 5.

| entry kind | forms |
| --- | --- |
| parameter | value, units, source, choice, conditions, evidence, restate (judge), convert; across entries: ratio, order |
| equation | apply, solve, scaling, result_units, units, variable, typical, range, choice |
| process | order, next, previous, first, last, missing, inputs, outputs, tools, acceptance, stage, judge; across entries: sequence (which of two procedures of non-overlapping lifecycle stages comes first) |
| component | function, subsystem, interfaces, materials, failures, choice |
| requirement | value, units, source, choice, conditions, evidence, statement; across entries: compare |
| failure_mode | object, choice, cause, symptom, detection, mitigation, judge |
| sim_to_real | limitation, consequence, used_by, choice |
| design_rule | statement, check, choice |
| model_fault | classes, range, repair, evidence, related |
| every entry | subsystem, lifecycle, provenance (kind of source and confidence), quote (the source's own words), note (the caveat or the reasoning the entry carries), related (ids of related entries), used_by (where the workspace uses the entry); the last four only where the entry has a quote, a note, related ids or a user |

| engine | forms |
| --- | --- |
| error budgets | budget.metric (four statistics, two seeds, one contributor loosened), budget.term (the signed first-order term of a contributor), budget.sigma (the first-order sigma, at the nominal priors or with one contributor loosened or tightened), budget.close, budget.rank, budget.share |
| illuminator plant | plant.predict, plant.channels, plant.separability, plant.diagnose |
| document review | review.defects |
| drawn optical path | optics.incidence, optics.point, optics.distance, optics.value |

| rig | what it configures |
| --- | --- |
| rig.plant | actuator values of the illuminator alignment rig that null three sensors |
| rig.mirror_null | tip-tilt of a mirror mount against a detector |
| rig.heater_trim | heater power of a temperature-controlled block |
| rig.pumpdown | pump speed of a vacuum chamber |
| rig.droplet | flow and drive frequency of a droplet generator |
| rig.dose_atten | optical density of a filter in front of a photodiode amplifier |

## 4. How an answer is graded

The grader is `euvds/tasks/grader.py`; it reads `/tests/expected.json` and the answer file
and writes the reward.  A key of the answer object is scored by its type:

| type | what it expects | score |
| --- | --- | --- |
| number | a number, with units when the key has them | 1 inside the tolerance (0.7 number, 0.3 units) |
| range | a number inside a published interval | 1 inside, 0 outside |
| exact | a string | normalised equality |
| choice | the letter or the text of an option | 1 for the right option |
| set | a list of strings | size of the intersection over the union |
| ordered | a list of strings in order | longest common subsequence over the length |
| text | free text | share of the concepts of the reference that the text contains |
| map | an object of keys | mean of the keys |
| band | a number | 1 inside the band, linear decay outside |
| value | a number | the number itself, clipped to [0, 1] |

Three top-level answer types exist.  `keys` is the default: the weighted mean of the keys.
`judge` scores free text against a rubric: an external judge (`EUVDS_JUDGE_CMD`) when one
is configured, otherwise a deterministic concept proxy that measures the share of the weighted
concepts of the rubric that the text contains.  `rig` sends the configuration to the rig or
the emulator and compares the measurement with the acceptance band of the card; a setting outside
the range stated in the card is rejected and scores 0.

An `engine` block in `expected.json` replaces the stored keys by values that the
workspace's own code recomputes from the case: the error-budget engine, the plant, the review
generator, the optics geometry, the formulas of the knowledge base, the rig emulators.  Two
engine tasks score the answer themselves: `plant.diagnose` (the share of a fault signature
that the proposed repair removes, plus the root cause) and `review.defects` (hits minus false
alarms over planted defects).

## 5. Open book and closed book

An open-book task runs in an image that holds the project at `/opt/euvds` without
`euvds/tasks`: the agent can read the code, the budgets and the knowledge base, and cannot
read or regenerate the answers.  A closed-book task runs in a bare Python image: the question is
answered from what the model knows.  The Dockerfiles are in `docker/`:

    docker/agent-open.Dockerfile     the project without the task machinery
    docker/agent-closed.Dockerfile   a bare Python
    docker/verifier.Dockerfile       the project with the grader and the engines
    docker/build.sh                  builds (and with --push pushes) the three images

The image names are set in `euvds/tasks/harbor.py` and can be overridden with
`EUVDS_AGENT_OPEN_IMAGE`, `EUVDS_AGENT_CLOSED_IMAGE` and `EUVDS_VERIFIER_IMAGE`.

## 6. The corpus

The corpus is a deterministic build artefact, not a directory of tens of thousands of task
directories.  Harbor task directories are materialised from it on demand.

    euvds/tasks/corpus/tasks.jsonl.gz   one task record per line (gzip, fixed timestamp)
    euvds/tasks/corpus/manifest.json    counts and the checksum of the tasks file
    euvds/tasks/corpus/coverage.json    which knowledge entries have tasks, and which forms
    euvds/tasks/corpus/coverage.md      the same, readable

Commands:

    python3 -m euvds.tasks build [--scale S] [--instances N] [--kinds knowledge,engine,rig]
    python3 -m euvds.tasks stats
    python3 -m euvds.tasks coverage
    python3 -m euvds.tasks harness [--sample N] [--seed S] [--scale S] [--instances N] [--full] [--cli N] [--all-knowledge]
    python3 -m euvds.tasks materialise [--ids ID,ID] [--sample N] [--seed S] [--out DIR] [--full] [--rig-cmd] [--judge-cmd]
    python3 -m euvds.tasks show ID
    python3 euvds/tasks/verify_tasks.py            # self-checks of the generator and of the corpus
    python3 euvds/tasks/validate_sample.py [DIR]   # runs solve.sh and test.sh of materialised tasks on the host

`--instances` is the number of drawn numeric cases of every equation and every unknown; the
typical values of the entry are always the first case.  `--scale` sets the number of machine
states of the diagnosis and review tasks, the number of drawn fault magnitudes and the cap on
cross-entry tasks.  Everything random is seeded from the task id, and the gzip stream carries no
timestamp, so a rebuild gives a byte-identical tasks file.

### Counting honestly

A record is not the same thing as a question.  The manifest separates them:

| field | meaning |
| --- | --- |
| records | every task record in the corpus |
| questions | records that are a question of their own |
| parameterised_instances | records that are one drawn case of a question the corpus also asks with other numbers or another seed: equation.apply and equation.solve beyond the typical values, plant.predict and plant.channels beyond the typical magnitude, every seed of plant.diagnose and review.defects, the second seed of budget.metric |
| cross_entry_tasks | tasks that need two or more knowledge entries (parameter.ratio, parameter.order, requirement.compare, process.sequence) |
| judge_tasks | tasks scored against a rubric |
| rig_tasks | tasks scored by a measurement |

The manifest of the corpus delivered earlier on 2026-12-05 (71,229 records) counted every `equation.apply`,
`plant.predict` and `plant.channels` record as a question, although the table above says that a drawn
case is an instance: its 49,618 questions were 9,265 too many.  The rule was corrected before
the rebuild, and the manifest of the corpus below follows the table.

### The delivered corpus

Built on 2026-12-06 at scale 1.0 with 40 drawn cases per equation and unknown, from the knowledge base of 7,421 entries and 1,624 sources and from the delivered design point; rebuilt the same day after the wording of REQ-045 was corrected.

| | |
| --- | --- |
| task records | 175,103 |
| questions of their own | 106,997 |
| parameterised instances | 68,106 |
| cross-entry tasks | 8,229 |
| judge tasks | 5,845 |
| rig tasks | 421 |
| forms | 100 |
| knowledge entries with at least one task | 7,421 of 7,421 |
| size of `tasks.jsonl.gz` | 13,272,458 bytes |
| sha256 of `tasks.jsonl.gz` | 3c786d331ac3bfc6611982f9b19bd34735fe44979e9444bbcca2ac99307c5426 |

By kind: knowledge 163,084, engine 11,598, rig 421.  Questions of their own by kind: knowledge 103,450, engine 3,126, rig 421.

By verification: deterministic 96,122, recomputed by the grader 72,715, judge 5,845, rig 421.

By book: closed 163,222, open 11,881.

By depth: recall 35,957, comprehension 46,468, application 72,220, analysis 14,613, synthesis 5,845.

By evidence level of the knowledge behind the task: page-opened 46,194, search-index-text 103,810, snippet-only 39, inference 25,060 (the engine and rig tasks, the formulas and entries of the workspace itself, and the cross-entry tasks that use them).

Records dropped because the instruction gave the answer away: 257.  Records dropped as ungradable: 10.

The forms with the most records: equation.solve 43,696, equation.apply 17,421, entry.provenance 7,421, entry.quote_statement 6,640, entry.quote 6,639, entry.subsystem 6,381, entry.lifecycle 6,162, process.next 4,009, process.previous 4,009, parameter.ratio 3,132, plant.predict 2,844, requirement.compare 2,703, plant.diagnose 2,400, parameter.order 2,394.

61,117 (37 %) of the 163,084 knowledge records are `equation.apply` and `equation.solve`: the formulas of the knowledge base with drawn numbers.  Raising `--instances` and `--scale` raises the number of records; the number of questions is bounded by the knowledge base and by the code of the model.  The knowledge base gave 13.9 questions per entry in this build.

## 7. What the generator refuses to emit

- **A task whose instruction gives the answer away.**  A text key whose reference answer is a
  phrase of the instruction is a copy task; a rubric criterion whose concepts are all in the
  instruction is met before the agent writes anything.  Such criteria are removed, and a record
  without criteria is dropped.  The number of dropped records is in the manifest
  (`params.leak_drops`).
- **A judge task without a rubric**, or a record that does not validate.
- **An engine task without an engine block**, or a rig task without a rig card.
- **A non-reproducible record.**  Options, draws and shuffles are seeded from the task id.

## 8. What is verified, and what is not

Verified here, on the host:

- `verify_tasks.py` generates a sample of every kind of task, validates the records, checks
  that ids are unique, that the book of every task matches its kind, that the reference answer
  scores 1, a missing answer 0 and a wrong answer less than 1, that no answer leaked into an
  instruction, materialises tasks of every answer type and runs the verifier on them, and
  compares the corpus on disk with its manifest.
- `validate_sample.py` runs `solve.sh` and `test.sh` of every materialised task with
  the container paths rewritten to a temporary directory, and checks the Harbor rules of
  `task.toml` and the bash syntax of both scripts.

Not verified here:

- **No container was built or run.**  Docker is not available in this environment, and Harbor is
  not installed.  The layout follows the Harbor task format as read from the Harbor sources;
  what a Harbor run does with these directories has not been observed.
- **The three images have not been built or pushed.**  The names in `harbor.py` are the
  intended ones.
- **No physical rig is connected.**  Every rig task in the delivered sample was graded by its
  emulator, and the runs are labelled emulated.

Limits of the tasks themselves:

- The knowledge behind the knowledge tasks is only as good as its sources: most entries rest on
  the text of a page as returned by a search tool, not on a page that was opened and read.  The
  evidence level of every task is in its metadata and in the manifest.
- The engine tasks depend on a schematic model of one design point.  Its priors, fault
  magnitudes and sensor noises are hypothetical.  A task about that model is a task about this
  project, not about a real machine.
- The judge proxy is a concept matcher, not a semantic judge.  It is deterministic and cannot
  be fooled by wording, but it cannot recognise a correct answer that uses other words.
- The rig emulators are analytic stand-ins for the response described in the card.

## 9. Results of the delivered build

| check | scope | result |
| --- | --- | --- |
| reference answer scores 1, missing answer 0, wrong answer below 1 | every knowledge record of the corpus (163,084) | 0 failures in 163,084 records, run in six shards |
| the same | a sample of 6,000 records spread over the 100 forms | 0 failures in 6,000 records |
| verifier script on materialised tasks | 200 tasks, two of every form | 200 of 200 passed: 144 deterministic, 34 recomputed by the engine, 10 scored by the judge proxy, 12 emulated rigs |
| rebuild | the whole corpus, built a second time | 175,103 records, byte-identical tasks file and manifest |
| self-checks | `python3 euvds/tasks/verify_tasks.py` | 17 of 17 passed |

The results of the project checks (integrity, imports, budgets, training environment, knowledge
base, task generator, design gate) are in `STATUS.md`.
