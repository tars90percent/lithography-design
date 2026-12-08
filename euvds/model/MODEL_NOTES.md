# EUV lithography scanner - schematic 3D model

## 1. What this is

A procedural Blender model of an extreme-ultraviolet (EUV) lithography machine of the
0.33 NA TWINSCAN NXE class.  The ASML TWINSCAN NXE:3800E was used as the reference for the
few published specifications.  The model covers the whole machine: the sub-fab drive laser,
the tin-plasma source, the illuminator, the projection optics box (POB), the reticle stage,
the two wafer stages, the wafer handling, the frames, the support systems, the enclosure and
the complete optical path.

It is **not** a product model.  No manufacturer drawings, photographs or CAD data were used,
and no logo or trade dress of any manufacturer is reproduced.  Most dimensions are estimates
chosen so that the optical path is self-consistent.  Every object carries a confidence flag
(section 5) that says how well its existence, its function and its geometry are supported.

Not modelled: the 0.55 NA High-NA generation (anamorphic 4x/8x reduction, eight projection
mirrors, half-size field).  Only the 0.33 NA layout is represented.

## 2. Files (folder `euvds/model/`)

| File | Content |
| --- | --- |
| `euv_lithography_scanner.blend` | The model (228 objects, about 73,500 triangles): collections, five view layers, five cameras, lights, a README text datablock |
| `euv_lithography_scanner.glb` | glTF export; the confidence metadata travels as node `extras` |
| `renders/<view>.png` | Rendered views (Cycles, CPU) |
| `renders/<view>_annotated.png` | The same views with labels; dot and stripe colour = confidence |
| `uncertainty_register.csv` | One row per object: subsystem, confidence, description, what is uncertain, basis |
| `register_summary.json` | Object counts by confidence and by subsystem |
| `MODEL_NOTES.md` | This file |
| `build_euv.py` | Builds everything and writes the .blend and the register |
| `render_euv.py`, `annotate.py`, `export_gltf.py` | Rendering, labelling, glTF export |
| `params.py`, `views.py`, `euvlib.py`, `mats.py`, `part_*.py` | Geometry, view definitions, helpers, materials, one module per subsystem |
| `verify_optics.py`, `design_illuminator.py` | Geometry self-check and the search that produced the illuminator layout |
| `check_glb.py`, `verify_outputs.py`, `finish_notes.py`, `build_test.py`, `preview.py` | Small helpers: sanity checks of the .blend and the .glb, notes post-processing, partial test builds |
| `../budgets/` (`euvds/budgets/`) | Error budgets on the model: optical path, overlay, focus, model fidelity (pure Python, no Blender) |
| `../gym/` (`euvds/gym/`) | Training environment on the budgets: fault injection, five task families, baselines, learners, results (pure Python, no Blender) |
| `../knowledge/` (`euvds/knowledge/`) | Requirements, failure modes, sim-to-real residuals and design rules, each with its source and verification level |
| `REALITY_CHECK.md` | The model against published values |

## 3. Rebuild, render, annotate

    cd euv_design_system                         # the project root; every command below is run from there
    python3 euvds/model/verify_optics.py         # geometry self-check, no Blender needed
    python3 euvds/budgets/error_budget.py        # error budgets, no Blender needed (see euvds/budgets/ERROR_BUDGETS.md)
    python3 euvds/budgets/verify_budgets.py      # self-checks of the budgets, no Blender needed
    python3 euvds/gym/verify_gym.py              # self-checks of the training environment
    python3 euvds/gym/run_gym.py                 # train, evaluate, write euvds/gym/results (a few minutes)
    python3 euvds/knowledge/render_knowledge.py  # validate and render the knowledge base
    blender -b --python-exit-code 1 -P euvds/model/build_euv.py
    blender -b euvds/model/euv_lithography_scanner.blend -P euvds/model/render_euv.py -- exterior cutaway_side optics_side cutaway_34 confidence subfab
    python3 euvds/model/annotate.py
    blender -b euvds/model/euv_lithography_scanner.blend -P euvds/model/export_gltf.py
    
    python3 run_all.py                           # the whole verification from one entry point (see README.md)

Blender 4.2 LTS, headless.  Rendering uses Cycles on the CPU (EEVEE is not available headless
in this environment).  A full-resolution view takes a few minutes on two cores.

## 4. Conventions

- Units are metres, Z is up.  The front of the machine (wafer load ports) faces -Y.
- The optical path lies in the XZ plane at y = 0 (the plane of incidence).
- Wafer plane z = 1.20 m, reticle plane z = 3.40 m at the illuminated field, POB axis at x = 0.
- The cut-away is done by splitting every vacuum vessel into a rear half and a front half
  (`FRONT_HALVES`) and by putting the front, left and roof enclosure panels into
  `ENCLOSURE_CUT`.  The cut-away view layers hide those collections and the wafer handlers.
  No booleans are used, so nothing is destroyed.
- 13.5 nm EUV light is drawn violet and the 10.6 um CO2 drive laser red.  Both are invisible;
  the colours are a visualization convention.  The rays are drawn as tubes of 12 mm radius,
  far thicker than the real beams, which are cones of rays.

| View layer | What it shows |
| --- | --- |
| `Full` | Everything (exterior views) |
| `Cutaway` | Front halves, front/left/roof enclosure panels and wafer handlers hidden |
| `Optics` | Only the vacuum modules and the optical path |
| `Confidence` | `Cutaway` with the material override `Confidence_Heatmap` |
| `Subfab` | `Cutaway` without the clean-room floor slab |

| Camera | Used for |
| --- | --- |
| `CAM_Exterior_34` | Exterior three-quarter view |
| `CAM_Cutaway_Side` | Cut-away side view and confidence map (orthographic) |
| `CAM_Optics_Side` | Optical path close-up (orthographic) |
| `CAM_Cutaway_34` | Cut-away three-quarter view |
| `CAM_Subfab` | Sub-fab view (orthographic) |

## 5. How uncertainty is signalled

Every object has custom properties `subsystem`, `confidence`, `uncertainty_note`, `basis`
and `description`, and its object colour is the confidence colour.

| Confidence | Meaning | Colour |
| --- | --- | --- |
| `high` | Published or documented fact, or a direct consequence of one | green |
| `medium` | The part or function is documented; its size and place are estimated | yellow |
| `low` | Plausible, but the geometry is largely my own construction | orange |
| `speculative` | Invented filler: pipes, cables, mounts, cabinets, enclosure styling | magenta |

The same data is in `uncertainty_register.csv` (one row per object), in the `Confidence`
view layer (heat map), in the labelled renders (dot and stripe colour, and the confidence
in brackets on the confidence map) and in the glTF export (node `extras`).

The register holds 228 objects: 7 high, 65 medium, 71 low, 85 speculative.

| Subsystem | high | medium | low | speculative | total |
| --- | --- | --- | --- | --- | --- |
| Drive laser (sub-fab) | 0 | 12 | 5 | 4 | 21 |
| EUV source | 1 | 12 | 20 | 14 | 47 |
| Enclosure | 2 | 0 | 0 | 7 | 9 |
| Environment | 1 | 1 | 0 | 1 | 3 |
| Frames | 0 | 2 | 1 | 2 | 5 |
| Illuminator | 0 | 3 | 6 | 13 | 22 |
| Optical path | 0 | 4 | 13 | 0 | 17 |
| Projection optics box | 0 | 4 | 5 | 10 | 19 |
| Reticle stage | 1 | 4 | 7 | 8 | 20 |
| Support systems | 0 | 0 | 0 | 19 | 19 |
| Wafer handling | 0 | 13 | 7 | 1 | 21 |
| Wafer stage | 2 | 10 | 7 | 6 | 25 |

## 6. What is documented, and where it comes from

| Fact used in the model | Source |
| --- | --- |
| 13.5 nm light; it is absorbed by almost everything, so the whole path is in high vacuum; reflective reticle; 4x reduction | ASML, "Making EUV: from lab to fab" (2022); ASML NXE:3400B / NXE:3400C product pages |
| Tin droplets are hit by two CO2 laser pulses (pre-pulse and main pulse), 50,000 times per second; collector mirror; illuminator | ASML, "Making EUV: from lab to fab" (2022) |
| NXE class: Zeiss 4x reduction optics, NA 0.33, exposure field 26 x 33 mm; wafer alignment at the measurement position; level sensor | ASML TWINSCAN NXE:3400B and NXE:3400C product pages |
| NXE:3800E: 220 wafers per hour at 30 mJ/cm2 | ASML TWINSCAN NXE:3800E product page |
| Six projection mirrors, Mo/Si multilayers, about 70 % reflectivity per mirror, roughly ten reflective surfaces from plasma to wafer | safeguard.sh explainer; semiconductorx.com |
| Chief ray angle at the reticle 6 degrees; magnification 1/4; NA 0.33; six mirrors | Zou et al., Opt. Express 33, 51051 (2025) |
| Reticle 152.4 mm square with a 104 x 132 mm patterned area; EUV pellicles exist | safeguard.sh explainer |
| CO2 drive laser from TRUMPF; amplification by more than 10,000x; focusing unit | TRUMPF EUV drive laser page |
| Drive-laser module in the sub-fab, a periscope that turns the beam 90 degrees, beam transport to the source module | US CBP ruling NY N350440 |
| FOUP loading dock, atmospheric wafer handler with two arms, airlock, vacuum wafer handler with two arms | US CBP ruling NY N336802 (EXE:5000; architecture only) |
| Wafers enter through an airlock; wafer handler robots | ASML EUV lithography systems page |
| TWINSCAN architecture: base frame, metrology frame, isolators, two wafer stages | ASML, "TWINSCAN: 20 years of innovation" (2021) |
| M1 lies 1369.621 mm below the reticle with a radius of curvature of 1565.388 mm; M2 lies 842.669 mm above M1 with a radius of 15703.249 mm (both distances vertex to vertex) | Zeiss patent US 7,973,908 B2, Table 4 (embodiment 2), an NA 0.25 design |
| Hydrogen buffer gas for debris mitigation in the source | US 11,874,608 / WO 2020/086478 |
| Turbomolecular pumps in EUV tools | Pfeiffer Vacuum, EUV lithography application page |
| Ellipsoidal collector geometry (schematic values) | OpenEUV project |

## 7. What is estimated, subsystem by subsystem

**Overall envelope.**  The enclosure is 7.6 m x 4.75 m x 4.55 m, plus the load ports in front
and the filter units on the roof.  No published overall dimensions were found; the envelope
was sized around the modelled modules.  The sub-fab height (2.4 m) is a guess.

**Source.**  Horizontal vessel about 1.04 m in diameter and 2.1 m long; plasma-to-IF distance
1.50 m; collector 650 mm clear diameter, ellipsoidal, 60 degree collection half-angle
(3.14 sr).  A secondary source quotes "up to 5.5 sr" for the collector; this geometry does
not reach that.  Droplet generator, catcher, hydrogen ring, pumps, saddles and frame:
documented functions, invented shapes and positions.

**Illuminator.**  The sequence IF, condenser, field facet mirror, pupil facet mirror, relay
mirrors, reticle is documented.  The layout is my own: a planar zig-zag in the plane of
incidence, found with a random search (`design_illuminator.py`) under constraints (no beam
blocking or crossing, clearances, all incidence angles at most 25 degrees).  A real
illuminator is three-dimensional.  The facet counts (69 and 52) are schematic; real facet
mirrors carry hundreds of facets.  The condenser (400 mm diameter, 1.05 m from the IF)
accepts about 10.8 degrees of the 13.9 degree cone that leaves the collector, so the outer
part of the cone would be vignetted.

**Projection optics box.**  The M1 and M2 distances and radii of curvature come from
Table 4 of the Zeiss patent (US 7,973,908 B2, embodiment 2: an NA 0.25 design with a 1500 mm
object-to-image track, not a prescription of the NXE optics); the M1 and M2 diameters are
estimates.  M3 to M6 positions, diameters and curvatures are schematic.  All six mirrors are drawn as spheres; the real
surfaces are aspheric.  The body (1.04 m diameter, 1.18 m high), the neck, the mirror block
plate, the mounts and the sensors are my construction.

**Reticle stage.**  6 degree tilt, 152.4 mm reticle, 104 x 132 mm patterned area,
electrostatic chuck, short-stroke stage on a long-stroke carriage, balance mass.  Chamber
size, stage sizes, handler, library and pods are invented.  Whether a pellicle is installed
in this tool is not verified.

**Wafer stage.**  Two stages (exposure and measurement position), electrostatic chucks,
300 mm wafers, mirror blocks, interferometer boxes, alignment and level sensors above the
measurement position.  Sizes and positions are estimates.

**Wafer handling.**  Three FOUP load ports, atmospheric handler with two arms, airlock with
two gate valves, vacuum handler with two arms.  The architecture is documented; all shapes,
the number of ports and the positions are mine.

**Frames.**  Base frame block, three pneumatic isolators, simplified metrology-frame portal.
The real metrology frame is a massive structure that carries the POB, the reticle stage and
the measurement systems; here it is a portal behind them.

**Support systems.**  Racks, cooling unit, gas cabinet, roughing pump, cable tray, pipework:
all generic and speculative.

**Enclosure.**  The styling is my interpretation (panels, window band, blue stripe, filter
units, status light, operator screen).  The lettering is generic.

**Sub-fab.**  Seed laser, three amplifier tubes with RF amplifiers, periscope unit with a
45 degree mirror, cabinets, gas cylinders.  The customs ruling lists these functions; the
packaging is a guess.

## 8. Geometry self-check (`verify_optics.py`)

| Mirror | x (m) | z (m) | Incidence (deg) | Origin of the numbers |
| --- | --- | --- | --- | --- |
| Condenser C0 | -1.050 | 2.000 | 8.5 | schematic |
| Field facet mirror | -1.775 | 2.222 | 22.5 | schematic |
| Pupil facet mirror | -0.617 | 2.839 | 22.5 | schematic |
| Relay R1 | -0.826 | 2.151 | 8.2 | schematic |
| Relay R2 | -0.284 | 2.978 | 21.5 | schematic |
| Relay R3 | -0.233 | 2.680 | 10.9 | schematic |
| M1 | 0.000 | 2.030 | 2.9 | distance and radius from the Zeiss patent; diameter estimated |
| M2 | 0.030 | 2.873 | 8.6 | distance and radius from the Zeiss patent; diameter estimated |
| M3 | 0.150 | 2.150 | 24.2 | schematic |
| M4 | 0.400 | 2.480 | 15.9 | schematic |
| M5 | 0.300 | 1.420 | 18.2 | schematic |
| M6 | 0.120 | 1.720 | 20.9 | schematic |

- The chief ray is neither blocked by nor crosses any mirror it is not meant to hit.
- Mask to M1: 1.370 m (patent: 1369.621 mm).  M1 to M2: 0.842669 m (patent: 842.669 mm); both
  are vertex to vertex along the optical axis, the definition the patent gives.  Between the
  points where the drawn chief ray meets the mirrors they are 1.368 m and 0.840669 m.
  Mask to wafer: 2.200 m (design value).
- Illumination beam: 12.0 degrees to the POB axis, i.e. 6 degrees to the reticle normal.
  The imaging chief ray is parallel to the POB axis.
- Collector: 60.0 degree half-angle seen from the plasma (3.14 sr); cone half-angle to the
  intermediate focus 13.9 degrees.

This is a geometric self-check of the drawn centre line, not an optical design.  No ray
tracing of real cones is done, the mirror curvatures are stand-ins, and the layout is not
guaranteed to form a good image.

## 9. Known compromises (read this before using the model)

1. The illuminator is planar (all mirrors in the plane of incidence); the real one is
   three-dimensional.
2. The condenser vignettes the outer part of the source cone (10.8 of 13.9 degrees).
3. The collector collects 3.14 sr, less than the "up to 5.5 sr" quoted by a secondary source.
4. The POB neck (outer radius 0.155 m) is too narrow for the full imaging beam: the field is
   132 mm wide at the reticle and the NA at the reticle is 0.0825, so at the base of the neck
   the beam envelope reaches about 0.21 m from the axis.  A real POB has a wide opening
   under the reticle stage.
5. M3 to M6, and the diameters of M1 and M2, are schematic.  The four M1 and M2 numbers are
   borrowed from Table 4 of the Zeiss patent, an NA 0.25 design; its asphere columns C and G
   are missing from every accessible copy, so it could not be used as a prescription.
6. Beams: the colours are conventions, the rays are 12 mm tubes, the source cones are
   envelopes, and the two CO2 pulses are drawn as one continuous beam.
7. The tin droplet stream is drawn 3 mm thick (real droplets are 25 to 30 um) and the plasma
   is enlarged about 25 times so that they are visible.
8. The exterior is my interpretation, not a likeness of any real machine.
9. The cut-away is a visualization: front halves and panels are hidden, not sectioned.
10. Support systems, pipework, cabling and mounts are invented.
11. Until 2026-12-06 M2 was drawn 12.7 mm too low (0.830 m above M1 instead of 0.842669 m)
    and the budget measured the distance between the two points where the chief ray meets the
    mirrors instead of between the vertices.  Both were corrected; the model now holds the
    patent's vertex distance (`euvds/budgets/ERROR_BUDGETS.md`, section 5).

## 10. What could not be verified

- The prescription of the NXE projection optics.  US 7,973,908 B2 was read in full, but it
  has no NA 0.33 embodiment: the four numbers the model borrows are Table 4, an NA 0.25 design
  with a 1500 mm track, and its asphere columns C and G are missing from every accessible copy
  (`docs/DESIGN_GATE_INVESTIGATION.md`, sections 4 and 9).
- The real three-dimensional layout of the illuminator.
- Overall machine dimensions, the collector diameter, the drive-laser power, the number of
  load ports, and the mechanical details of the reticle stage.

## 11. Sources

- ASML, "Making EUV: from lab to fab" (2022): https://www.asml.com/en/company/stories/2022/making-euv-lab-to-fab
- ASML, EUV lithography systems (overview): https://www.asml.com/en/products/euv-lithography-systems
- ASML, TWINSCAN NXE:3400B: https://www.asml.com/en/products/euv-lithography-systems/twinscan-nxe3400b
- ASML, TWINSCAN NXE:3400C: https://www.asml.com/en/products/euv-lithography-systems/twinscan-nxe3400c
- ASML, TWINSCAN NXE:3800E: https://www.asml.com/en/products/euv-lithography-systems/twinscan-nxe-3800e
- ASML, "TWINSCAN: 20 years of innovation" (2021): https://www.asml.com/en/news/stories/2021/twinscan-20-years-innovation
- TRUMPF, EUV drive laser: https://www.trumpf.com/zh_CN/solutions/applications/euv-lithography/euv-驱动激光
- US CBP ruling NY N350440: https://www.customsmobile.com/rulings/docview?doc_id=NY+N350440
- US CBP ruling NY N336802 (customsmobile.com rulings database, doc_id NY N336802)
- Zeiss patent US 7,973,908 B2: https://patents.google.com/patent/US7973908B2/en
- safeguard.sh, "How EUV lithography machines work": https://www.safeguard.sh/resources/blog/how-euv-lithography-machines-work-tin-plasma-light-sources-multilayer-mirrors-reticles-wafer-stages-and-high-na
- semiconductorx.com, ASML EUV: https://semiconductorx.com/wfe-asml-euv.php
- Zou et al., "Design of an extreme ultraviolet lithography projection objective ...", Opt. Express 33, 51051 (2025): https://opg.optica.org/abstract.cfm?URI=oe-33-24-51051
- WO 2020/086478 (hydrogen flow in an EUV source): https://patents.google.com/patent/WO2020086478A1/en
- Pfeiffer Vacuum, EUV lithography: https://www.pfeiffer-vacuum.com/ar/en/applications/euv-lithography/
- OpenEUV, projection optics box design notes: https://github.com/GitHub30/OpenEUV/blob/main/docs/design/05_projection_optics.md

## 12. Training environment and knowledge base

- `euvds/gym/` turns the optical path budget into a machine that can fail: a hidden state, the
  nonlinear forward model of the illuminator, twelve noisy sensors and thirty fault classes
  (`euvds/gym/plant.py`).  Five task families - diagnosis, experiment design, budget closure,
  production drift and design review - are scored by the budget engine, so every reward is
  verifiable.  `euvds/gym/README.md` describes the tasks, the baselines and the learners,
  `euvds/gym/results/RESULTS.md` the measured results and the figures, `euvds/gym/verify_gym.py`
  the self-checks.
- `euvds/knowledge/` holds 7,421 entries: published requirements, parameters, equations,
  procedures and components from the literature and from vendor and patent sources, failure
  modes, residuals between the simulation and a real machine, and design rules of the
  model.  Each entry names its source and how far that source was verified.
  `euvds/knowledge/KNOWLEDGE_BASE.md` is the rendered view; `euvds/knowledge/render_knowledge.py`
  validates and re-renders it.
- `REALITY_CHECK.md` compares the model with published values, `euvds/gym/REALITY_CHECK.md`
  does the same for the training environment.
- None of it is ASML data.  The priors, the fault magnitudes, the sensor noises and the
  production limits are hypothetical, and each is labelled as such.

