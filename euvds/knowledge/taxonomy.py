"""Subsystem and lifecycle taxonomy shared by the knowledge base and the task generator.

Every knowledge entry and every generated task is placed in one subsystem and in one or more
lifecycle stages.  Both lists are closed: render_knowledge.py rejects anything else, and the
task generator reports coverage against the product of the two.
"""

SUBSYSTEMS = {
    "source": "EUV source: tin droplet generator, pre-pulse and main-pulse drive lasers, collector "
              "mirror, tin supply and recovery, debris mitigation, spectral purity, intermediate focus",
    "illuminator": "illumination optics: condenser, field facet mirror, pupil facet mirror, relay "
                   "mirrors, pupil shaping, slit, dose and uniformity control",
    "reticle": "reticle (reflective mask), pellicle, reticle stage, reticle handler and library",
    "projection_optics": "projection optics box: mirrors, their mounts and alignment, imaging "
                         "properties, thermal and dynamic stability",
    "coatings": "multilayer mirror technology shared by collector, illuminator, projection optics and "
                "reticle: Mo/Si and other Bragg coatings, substrates, polishing, surface metrology, "
                "cleaning, damage and lifetime",
    "wafer_stage": "wafer stage: planar motor, chuck, balance mass, position measurement, "
                   "interferometers and encoders, stage dynamics",
    "metrology": "alignment, level, focus and overlay metrology; dose and focus control; calibration "
                 "of the machine's own sensors",
    "wafer_handling": "wafer handler, load ports, FOUP interface, air locks and wafer transport",
    "vacuum": "vacuum vessels, pumps, pressure and gas control, hydrogen, outgassing",
    "thermal": "temperature control, cooling, materials and thermal expansion",
    "contamination": "particles, tin debris, outgassing, surface protection, cleaning",
    "control": "control software, timing, recipes, data acquisition, diagnostics, host interface",
    "facilities": "sub-fab, drive laser plant, power, cooling water, gases, vibration isolation, "
                  "cleanroom, safety and logistics",
    "machine": "system level: architecture, enclosure, frames, integration, qualification, "
               "throughput, reliability, cost of ownership",
    "process": "lithography process at the wafer: resist, dose, focus, overlay, critical dimension, "
               "stochastics, stitching, optical proximity correction",
}

LIFECYCLE = {
    "requirements": "specification, budgets, trade studies, requirement flow-down",
    "concept": "architecture, feasibility, modelling and simulation",
    "design": "detailed design of optics, mechanics, electronics and software",
    "verification": "analysis, prototypes, tests, design verification, risk closure",
    "manufacture": "fabrication, coating, polishing, part metrology, module assembly",
    "integration": "system assembly, alignment, calibration, bring-up",
    "qualification": "system qualification, acceptance testing, reliability demonstration",
    "deployment": "shipping, installation, site acceptance, ramp to production",
    "operation": "production use, recipes, monitoring, maintenance, upgrades",
    "end_of_life": "decommissioning, recycling, disposal",
}

# kind -> (id prefix, file, one-line description)
KINDS = {
    "requirement": ("REQ-", "requirements.yaml", "a published or model requirement with a value"),
    "failure_mode": ("FM-", "failure_modes.yaml", "a way a component or the machine fails or degrades"),
    "sim_to_real": ("SIM-", "sim_to_real.yaml", "what the workspace model leaves out"),
    "design_rule": ("RULE-", "design_rules.yaml", "a relation that follows from geometry or physics"),
    "model_fault": ("MF-", "model_faults.yaml", "a fault class of the training environment"),
    "parameter": ("PAR-", "parameters.yaml", "a named quantity with a value, units and conditions"),
    "equation": ("EQ-", "equations.yaml", "a formula with declared variables"),
    "process": ("PROC-", "process.yaml", "an ordered procedure with inputs, outputs and acceptance"),
    "component": ("COMP-", "components.yaml", "a part or assembly: function, interfaces, materials"),
}

# Keyword fallback used only for entries that carry no subsystem tag (none in the delivered base).
_KEYWORDS = (
    ("coatings", ("multilayer", "mo/si", "bilayer", "coating", "polish", "roughness", "substrate")),
    ("source", ("droplet", "plasma", "collector", "tin", "drive laser", "co2", "intermediate focus",
                "debris", "out-of-band", "spectral", "pre-pulse", "prepulse")),
    ("illuminator", ("illuminat", "condenser", "facet", "relay mirror", "pupil", "slit")),
    ("reticle", ("reticle", "mask", "pellicle")),
    ("projection_optics", ("projection", "pob", "m1", "m2", "numerical aperture", "magnification",
                           "depth of focus")),
    ("wafer_stage", ("wafer stage", "wafer table", "planar motor", "chuck", "interferometer", "encoder")),
    ("metrology", ("metrology", "alignment sensor", "level sensor", "overlay", "focus", "calibration")),
    ("wafer_handling", ("wafer handler", "load port", "foup", "air lock", "wafer transport")),
    ("vacuum", ("vacuum", "pump", "outgassing", "hydrogen", "pressure")),
    ("thermal", ("thermal", "cooling", "temperature", "expansion")),
    ("contamination", ("particle", "contamin", "cleaning", "debris")),
    ("control", ("software", "control", "recipe", "timing", "actuator", "diagnos")),
    ("facilities", ("sub-fab", "subfab", "cleanroom", "clean-room", "power", "cooling water", "logistics")),
    ("process", ("resist", "dose", "stochastic", "critical dimension", "opc", "stitching")),
)


def infer_subsystem(text):
    """Best-effort subsystem for a text that carries no tag."""
    low = text.lower()
    for name, words in _KEYWORDS:
        if any(w in low for w in words):
            return name
    return "machine"


def normalise_lifecycle(value):
    """A lifecycle tag as a list, whatever way it was written."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return list(value)
