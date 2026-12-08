# Knowledge entry contract

This file defines what a knowledge entry of the EUV design system is.  It is the contract for
everybody who adds entries, including research agents that return drafts in the format of the
last section.  `euvds/knowledge/render_knowledge.py` validates the files against it.

## What belongs in the knowledge base

Facts and procedures that a team would need to design, build, qualify, ship and run an EUV
lithography machine, at the level of detail that lets somebody act: a number with its units and
the conditions under which it holds, a formula with its variables, an ordered procedure with its
acceptance criterion, a component with its function and interfaces, a way a part fails, a
published requirement, a rule that follows from physics or geometry.

One fact per entry.  The statement must be understandable on its own, without the other fields.

## Kinds

| kind | file | id prefix | what it is |
|---|---|---|---|
| requirement | requirements.yaml | REQ- | a published or model requirement, with a value when it has one |
| failure_mode | failure_modes.yaml | FM- | a way a component or the machine fails or degrades |
| sim_to_real | sim_to_real.yaml | SIM- | what the workspace model leaves out (workspace only) |
| design_rule | design_rules.yaml | RULE- | a relation that follows from geometry or physics |
| model_fault | model_faults.yaml | MF- | a fault class of the training environment (workspace only) |
| parameter | parameters.yaml | PAR- | a named quantity with a value, units and conditions |
| equation | equations.yaml | EQ- | a formula with declared variables |
| process | process.yaml | PROC- | an ordered procedure with inputs, outputs, tools, acceptance |
| component | components.yaml | COMP- | a part or assembly: function, interfaces, materials |

## Fields every entry has

| field | required | meaning |
|---|---|---|
| id | yes | unique; the prefix of the kind, then a number |
| subsystem | yes | one value of the subsystem list below |
| lifecycle | yes | one or more values of the lifecycle list below |
| subject | yes | the thing the entry is about, a short noun phrase |
| statement | yes | the fact or procedure in one or two self-contained sentences |
| source | yes | id of a source in sources.yaml, or the id of the "no source" entry for an inference |
| source_type | yes | primary, paper, secondary, third-party or inference |
| verification | yes | page-opened, search-index-text, snippet-only or inference |
| confidence | yes | high, medium or low |
| used_by | no | which part of the workspace uses the entry; none when nothing does |
| quote | yes for a sourced parameter, equation, process or component | a sentence copied verbatim from the source that carries the fact |
| note | no | what the source does not say, or the reasoning of an inference |
| related | no | ids of other entries that belong to this one |

## Fields of each kind

**parameter**: `name` (the quantity, for example "droplet diameter"), `value` (a number,
a [low, high] range or a string), `units` ("1" for a dimensionless value), `conditions`
(when the value holds), optional `symbol` and `uncertainty`.

**equation**: `expression` (plain arithmetic over the declared names: numbers, + - * / **,
the functions sqrt, sin, cos, tan, asin, acos, atan, atan2, exp, log, log10, abs, radians,
degrees and the constants pi and e; lambda is allowed as a name), `result` (the quantity
the expression computes), `variables`: a list of {name, units, description, typical}.

Optional in an equation: `result_units` (the units of the result) and `result_description`
(what the result is, when `result` is a symbol).  Optional per variable: `domain`
("positive", "negative" or [low, high]: where the variable is defined, so that an equation with
several real solutions still has one answer), `range` ([low, high] of plausible values that
generated exercises draw from; the typical value must lie inside it), `integer: true` for a
whole number and `constant: true` for a physical constant, whose range may then have equal
ends.  Optional for the entry: `constraint` (an arithmetic expression over the declared
variables that must be positive for a draw to be usable, for example a - c for an ellipsoid
with semi-major axis a and focal distance c).

A relation between two sides that is not "result = expression" is stored as its difference:
`expression` is "(left) - (right)" and `relation` is [left, right].  Generated exercises then
ask for the value of one variable that makes both sides equal.

**process**: `steps` (at least two short imperative sentences in the order they are done),
`inputs`, `outputs` (not empty), `tools` (lists), `acceptance` (how to know
the process was done right), optional `failure_modes` (ids of failure modes that can
happen during it).

**component**: `function`, `interfaces`, `materials` (lists; empty when the
source does not say), optional `failure_modes` (ids).

**failure_mode**: optional `cause`, `symptom`, `detection`, `mitigation`
when the source states them, optional `objects` (names from the uncertainty register).

**requirement**: `value` and `units` when the requirement has a number, optional
`conditions`.

**design_rule**: `check` (where the rule is checked numerically), optional.

## Subsystems

source, illuminator, reticle, projection_optics, coatings, wafer_stage, metrology,
wafer_handling, vacuum, thermal, contamination, control, facilities, machine, process

| subsystem | covers |
|---|---|
| source | tin droplet generator, pre-pulse and main-pulse drive lasers, collector mirror, tin supply and recovery, debris mitigation, spectral purity, intermediate focus |
| illuminator | condenser, field facet mirror, pupil facet mirror, relay mirrors, pupil shaping, slit, dose and uniformity control |
| reticle | reticle (reflective mask), pellicle, reticle stage, reticle handler and library |
| projection_optics | projection optics box: mirrors, mounts, alignment, imaging properties, thermal and dynamic stability |
| coatings | multilayer mirror technology shared by collector, illuminator, projection optics and reticle: Mo/Si and other Bragg coatings, substrates, polishing, surface metrology, cleaning, damage, lifetime |
| wafer_stage | planar motor, chuck, balance mass, position measurement, interferometers and encoders, stage dynamics |
| metrology | alignment, level, focus and overlay metrology; dose and focus control; calibration of the machine's own sensors |
| wafer_handling | wafer handler, load ports, FOUP interface, air locks, wafer transport |
| vacuum | vacuum vessels, pumps, pressure and gas control, hydrogen, outgassing |
| thermal | temperature control, cooling, materials, thermal expansion |
| contamination | particles, tin debris, outgassing, surface protection, cleaning |
| control | control software, timing, recipes, data acquisition, diagnostics, host interface |
| facilities | sub-fab, drive laser plant, power, cooling water, gases, vibration isolation, cleanroom, safety, logistics |
| machine | system level: architecture, enclosure, frames, integration, qualification, throughput, reliability, cost of ownership |
| process | lithography process at the wafer: resist, dose, focus, overlay, critical dimension, stochastics, stitching, optical proximity correction |

## Lifecycle stages

requirements, concept, design, verification, manufacture, integration, qualification, deployment,
operation, end_of_life

| stage | covers |
|---|---|
| requirements | specification, budgets, trade studies, requirement flow-down |
| concept | architecture, feasibility, modelling and simulation |
| design | detailed design of optics, mechanics, electronics and software |
| verification | analysis, prototypes, tests, design verification, risk closure |
| manufacture | fabrication, coating, polishing, part metrology, module assembly |
| integration | system assembly, alignment, calibration, bring-up |
| qualification | system qualification, acceptance testing, reliability demonstration |
| deployment | shipping, installation, site acceptance, ramp to production |
| operation | production use, recipes, monitoring, maintenance, upgrades |
| end_of_life | decommissioning, recycling, disposal |

## Sources

`sources.yaml` lists every source: `id, title, publisher, url, type, verification, note`.
`type` is what the source is (primary: the manufacturer's own page or a patent; paper:
peer-reviewed; secondary: news, wiki or a vendor page that reports somebody else's figure;
third-party: an independent study; inference: no source).  `verification` is what was done
with the page:

| level | meaning |
|---|---|
| page-opened | the page was fetched and read |
| search-index-text | the text of the page as returned by the search tool; the page was not opened |
| snippet-only | only the search-result snippet was seen |
| inference | no source: derived by reasoning, by hand calculation or by running the model |

## Draft format for research agents

A draft is one YAML document:

    area: <area id>
    sources:
      - id: A1
        title: ...
        publisher: ...
        url: https://...
        type: paper
        verification: search-index-text
        note: ...
    entries:
      - id: PAR-0001            # local ids, one counter per kind; they are renumbered on merge
        kind: parameter
        subsystem: source
        lifecycle: [design, operation]
        subject: Tin droplet
        name: diameter
        statement: Molten tin droplets of an LPP EUV source are about 25 um in diameter.
        value: 25
        units: um
        conditions: droplets of a 50 kHz source
        source: A1
        source_type: paper
        verification: search-index-text
        confidence: high
        quote: "Tin droplets about 25 microns across leave a generator at 70 m/s."
      - id: EQ-0001
        kind: equation
        ...
        source: NONE            # an inference: no source, no quote, a note with the reasoning
        source_type: inference
        verification: inference

## Rules for a draft

1. Only facts that a tool result in the same session showed.  A URL that was not returned by
   the search or fetch tool is not a source.  A quote is copied verbatim from the page text.
2. No proprietary or leaked data.  Published figures are fine; say who published them.
3. Prefer primary sources and papers.  A figure that only a secondary source reports is
   marked secondary and gets at most medium confidence.
4. Numbers carry units and conditions.  Ranges are written as [low, high].
5. An inference is allowed only where the sources leave a gap that reasoning closes; it names
   the reasoning in its note, has confidence low or medium, and is at most one entry in ten.
6. No entry repeats a statement that the digest lists.
7. Plain ASCII in ids; statements in English; write "um" for micrometre, "degC" for degree
   Celsius, "1/s" for hertz where a unit string is needed.
8. YAML: quote any string that contains a colon followed by a space, a leading symbol or a
   hash; a percent sign inside a quoted string is fine.

## How a draft enters the knowledge base

`python3 -m euvds.knowledge.merge_drafts --draft <file>` (or `--all <directory>`) merges a
draft.  It gives every cited source a register id (a URL the register already has keeps its
id), renumbers the entries, rewrites what refers to other entries and to sources, drops what
repeats the base or does not validate, and appends the rest to the YAML files without touching
what is there.  Every drop and every rewrite is listed in docs/KNOWLEDGE_MERGE_REPORT.md.

Three rewrites are worth knowing about.  An equation written as `name = expression` becomes
the register's form: `expression` over the input variables, with `name` as the result.  A
typical value written as text is read as a number when it is one ("30 um" with the declared
unit m becomes 3e-5; "0.5 to 0.8 for EUV systems" becomes the range [0.5, 0.8]); a text that
is not a quantity is left as it is, and the equation then has no numeric exercises.  A
variable whose range has equal ends is marked `constant: true`.
