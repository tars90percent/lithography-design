"""Rig tasks: a configuration is sent to a rig and the measurement is compared with the card.

A rig task is an explicit exception to the rule that a task is graded against a stored answer.
The task record carries a rig card that specifies the exact configuration of the physical
system: hardware, software, environment, calibration, state, procedure, response, measurement
uncertainty, acceptance, safety and data format.  The grader sends the configuration to the rig
named in the card (EUVDS_RIG_CMD) or, when no rig is connected, to the emulator named in the
card, and labels the result as emulated.
"""
import math
import random

from euvds.tasks import schema as S

SECTIONS = (("hardware", "Hardware"), ("software", "Software"), ("environment", "Environment"),
            ("calibration", "Calibration"), ("state", "State of the rig"), ("procedure", "Procedure"),
            ("model", "Response of the rig"), ("measurement_uncertainty", "Measurement uncertainty"),
            ("acceptance", "Acceptance"), ("safety", "Safety"), ("data_format", "Data format"))
EMULATED = ("emulated: no physical rig is connected, the measurement is computed from the response "
            "described in this card")


def card_text(card):
    L = ["## Rig card: " + card["title"], "", "Rig id: `%s`.  Mode: %s." % (card["id"], card.get("mode", EMULATED)), ""]
    for key, title in SECTIONS:
        v = card.get(key)
        if v:
            L += ["### " + title, "", str(v), ""]
    return "\n".join(L).rstrip() + "\n"


def _rec(tid, form, title, card, question, cfg, keys, metric, emulator, subsystem, lifecycle, book="closed", diff=3):
    answer = {"type": "rig", "card": card, "metric": metric, "emulator": emulator, "config_keys": list(keys)}
    return S.TaskRecord(id=tid, title=title, form=form, instruction=S.instruction(title, card_text(card) + "\n" + question,
                                                                                    answer),
                        oracle={"config": cfg}, answer=answer, verification="rig", book=book, subsystem=subsystem,
                        lifecycle=list(lifecycle), depth="application", difficulty=diff,
                        evidence={"verification": "inference", "confidence": "medium", "entries": [], "sources": [],
                                  "basis": "rig card " + card["id"]},
                        rig=card, tags=["rig", form.split(".")[-1]], time_limit_s=600)


def _r(v, nd):
    """Round to nd decimals, so that the card and the configuration state the same number."""
    return float(("%." + str(nd) + "f") % v)


def _sig(v, n):
    """Round to n significant digits."""
    return float(("%." + str(n) + "g") % v)


class Rigs(object):
    def __init__(self):
        from euvds.gym import plant as PL
        self.PL = PL

    # -- the illuminator alignment rig, emulated by the workspace plant
    def plant_config(self, case):
        """Actuator values that null the three production sensors (minimum-norm solution)."""
        import numpy as np
        PL = self.PL
        p = PL.Plant(seed=case["seed"])
        p.reset(case["seed"])
        for cid, m in case["faults"]:
            p.add_fault(PL.CLASS[cid], m)
        y0 = p.readout(noise=False)
        names = sorted(p.act)
        rows = [PL.CH_INDEX["spot"], PL.CH_INDEX["angle"], PL.CH_INDEX["dose"]]
        J = np.zeros((len(rows), len(names)))
        for k, name in enumerate(names):
            h = 1e-7
            J[:, k] = (PL.channel_values(PL.expand({name: h}))[:, 0] - PL.NOMINAL_CH)[rows] / h
        a = np.linalg.lstsq(J, -y0[rows], rcond=None)[0]
        cfg = {}
        for name, v in zip(names, a):
            r = PL.ACTUATOR_RANGE[name]
            v = float(min(max(float(v), -r), r))
            if v != 0.0:
                cfg[name] = float("%.6g" % v)
        return cfg

    def plant(self, scale):
        from euvds.tasks import grader as G
        PL = self.PL
        out = []
        pool = [c for c in PL.FAULT_CLASSES if c.kind != "sensor"]
        spec = {"spot": 25e-6, "angle": 10e-6, "dose": 0.02}
        for seed in range(int(round(300 * scale))):
            rnd = random.Random(S.seed_of("rig.plant", seed))
            n = rnd.choice((1, 1, 1, 2, 2))
            chosen = []
            for _ in range(n):
                c = rnd.choice([c for c in pool if all(c.element != PL.CLASS[k].element for k in chosen)])
                chosen.append(c.id)
            faults = [(cid, PL.CLASS[cid].sample(rnd)) for cid in chosen]
            case = {"seed": seed, "faults": faults, "spec": spec}
            if G.ENGINES["rig.plant"](case, {"config": {}})["ratio"]["value"] <= 1.2:
                continue                       # the machine is inside its limits without any alignment
            cfg = self.plant_config(case)
            keys = G.ENGINES["rig.plant"](case, {"config": cfg})
            if keys["ratio"]["value"] > 1.0:
                continue
            p = PL.Plant(seed=seed)
            p.reset(seed)
            for cid, m in faults:
                p.add_fault(PL.CLASS[cid], m)
            y = p.readout(noise=False)
            table = "\n".join("| %s | %s | %.4g |" % (ch.name, ch.units, y[i]) for i, ch in enumerate(PL.CHANNELS))
            fl = "; ".join("%s with magnitude %s %s" % (cid, S.fmt_number(m), PL.CLASS[cid].units) for cid, m in faults) \
                or "none"
            card = {
                "id": "rig-plant-s%d" % seed,
                "title": "Illuminator alignment rig",
                "mode": EMULATED + " (euvds.gym.plant)",
                "hardware": "29 motorised alignments of the illuminator optical path (six mirror tilts, twelve mirror "
                            "shifts, the condenser radius, the vessel expansion trim, two intermediate-focus "
                            "alignments, two plasma positioners, three reticle alignments) and twelve sensors: spot "
                            "position along the reticle, beam angle to the projection optics axis, accepted source "
                            "solid angle, beam landing positions on mirrors 2 to 6, intermediate focus position along "
                            "and across the beam, collector solid angle, incidence angle on the reticle.",
                "software": "euvds.gym.plant (Plant, add_fault, readout, channel_values); Python 3 with numpy.",
                "environment": "Clean-room floor at 20 degC.  The model is static: one measurement after the "
                               "actuators have settled.",
                "calibration": "Every sensor reads the deviation from the nominal layout; the actuator zero is the "
                               "nominal position.  The residual errors of the machine are those of seed %d." % seed,
                "state": "Machine seed %d.  Faults present: %s.  The twelve sensors now read (deviation from the "
                         "nominal layout, in the units of the sensor):\n\n| sensor | units | reading |\n|---|---|---|\n%s"
                         % (seed, fl, table),
                "procedure": "1. Read the twelve sensors.  2. Choose one value per actuator, in the units of the "
                             "parameter (rad for a tilt, m for a shift or a position, a fraction for the vessel "
                             "expansion).  3. The rig applies the values (clipped to the actuator ranges) and "
                             "reports the largest ratio of a production sensor to its limit.",
                "model": "euvds.gym.plant: the sensor values follow from the optical-path model for the sum of the "
                         "residual errors, the faults and the actuator values; the dose error is the relative "
                         "change of the accepted source solid angle.",
                "measurement_uncertainty": "The emulator is noise-free.  On hardware the sensor noise would be "
                                           "0.5 um for the spot, 0.5 urad for the angle and 0.003 sr for the dose.",
                "acceptance": "The ratio of the spot deviation to 25 um, of the angle deviation to 10 urad and of the "
                              "relative dose error to 2 % is at most 1.",
                "safety": "Actuator ranges: " + ", ".join("%s +- %s" % (k, S.fmt_number(v)) for k, v in
                                                           sorted(PL.ACTUATOR_RANGE.items())) + ".  A value outside "
                           "the range is clipped.",
                "data_format": "answer.json: {\"config\": {\"<parameter>\": <number>}}",
            }
            question = ("Set the actuators so that the three production sensors (spot, angle, dose) are inside "
                        "their limits.  Only the parameters named in the safety section are accepted.")
            out.append(_rec("euv.rig.plant.s%d" % seed, "rig.plant", "Align the illuminator rig", card, question, cfg,
                            sorted(PL.ACTUATOR_RANGE), {"name": "ratio", "lo": 0.0, "hi": 1.0, "falloff": 1.5},
                            {"kind": "rig.plant", "case": case}, "illuminator", ("integration", "qualification"),
                            book="open", diff=4))
        return out

    # -- benchtop rigs
    def mirror_null(self, scale):
        from euvds.tasks import grader as G
        out = []
        for k in range(int(round(40 * scale))):
            rnd = random.Random(S.seed_of("rig.mirror_null", k))
            case = {"distance_m": _r(rnd.uniform(0.5, 2.0), 2), "target_x_urad": _r(rnd.uniform(-300, 300), 1),
                    "target_y_urad": _r(rnd.uniform(-300, 300), 1), "range_urad": 1000.0}
            cfg = {"tilt_x_urad": case["target_x_urad"], "tilt_y_urad": case["target_y_urad"]}
            card = {
                "id": "rig-mirror-null-%d" % k, "title": "Tip-tilt mirror and position detector",
                "hardware": "A two-axis piezo tip-tilt mirror (range +-1000 urad, resolution 0.1 urad) and a "
                            "position-sensitive detector %s m downstream of the mirror." % case["distance_m"],
                "software": "The mirror controller takes the two tilt setpoints over a serial link.",
                "environment": "Optical table, 20 degC, ambient air.",
                "calibration": "The detector reads 0 um when the beam hits its centre with both tilts at 0 urad.",
                "state": "The beam is off-centre by a fixed but unknown offset that the tilts have to cancel: the "
                         "detector reads 0 um when tilt_x = %s urad and tilt_y = %s urad."
                         % (case["target_x_urad"], case["target_y_urad"]),
                "procedure": "1. Set tilt_x_urad and tilt_y_urad.  2. The rig settles and the detector is read.",
                "model": "offset_x = distance x (tilt_x - %s) and offset_y = distance x (tilt_y - %s), with the "
                         "distance in m and the tilts in urad; the reported offset is the distance of the spot from "
                         "the detector centre in um." % (case["target_x_urad"], case["target_y_urad"]),
                "measurement_uncertainty": "Detector noise 0.2 um; the emulator is noise-free.",
                "acceptance": "The offset is at most 1.0 um.",
                "safety": "Both tilts must lie between -1000 and 1000 urad.",
                "data_format": "answer.json: {\"config\": {\"tilt_x_urad\": <number>, \"tilt_y_urad\": <number>}}",
            }
            metric = {"name": "offset_um", "lo": 0.0, "hi": 1.0, "falloff": 2.0}
            if G.ENGINES["rig.mirror_null"](case, {"config": cfg})["offset_um"]["value"] > 1.0:
                continue
            out.append(_rec("euv.rig.mirror_null.v%d" % k, "rig.mirror_null", "Null the beam on the detector", card,
                            "Set the two tilts so that the beam hits the centre of the detector.", cfg,
                            ("tilt_x_urad", "tilt_y_urad"), metric, {"kind": "rig.mirror_null", "case": case},
                            "illuminator", ("integration", "qualification")))
        return out

    def heater_trim(self, scale):
        from euvds.tasks import grader as G
        out = []
        for k in range(int(round(40 * scale))):
            rnd = random.Random(S.seed_of("rig.heater_trim", k))
            case = {"base_C": 20.0, "target_C": _r(rnd.uniform(21.0, 24.0), 2),
                    "thermal_resistance_K_per_W": _r(rnd.uniform(0.3, 1.2), 2), "tau_s": _r(rnd.uniform(120, 600), 0),
                    "settle_s": _r(rnd.uniform(600, 1800), 0), "max_W": 20.0}
            gain = case["thermal_resistance_K_per_W"] * (1.0 - math.exp(-case["settle_s"] / case["tau_s"]))
            p = _r((case["target_C"] - case["base_C"]) / gain, 2)
            cfg = {"heater_W": p}
            card = {
                "id": "rig-heater-trim-%d" % k, "title": "Heated mirror block",
                "hardware": "A mirror block on a three-point mount with a resistive heater (0 to 20 W) and a "
                            "platinum resistance thermometer (resolution 0.01 K).",
                "software": "The heater controller takes the power setpoint; the thermometer is read after the "
                            "settling time.",
                "environment": "Chilled-water loop at 20.00 degC; still air.",
                "calibration": "With the heater off the block reads 20.00 degC.",
                "state": "The block starts at 20.00 degC and has to be held at %s degC." % case["target_C"],
                "procedure": "1. Set heater_W.  2. Wait %s s.  3. Read the thermometer." % case["settle_s"],
                "model": "The temperature rise after the settling time is heater_W x %s K/W x (1 - exp(-%s / %s)); "
                         "the reported value is the absolute difference between the reading and %s degC."
                         % (case["thermal_resistance_K_per_W"], case["settle_s"], case["tau_s"], case["target_C"]),
                "measurement_uncertainty": "Thermometer noise 0.01 K; the emulator is noise-free.",
                "acceptance": "The temperature error is at most 0.05 K.",
                "safety": "The heater power must lie between 0 and 20 W.",
                "data_format": "answer.json: {\"config\": {\"heater_W\": <number>}}",
            }
            metric = {"name": "temperature_error_K", "lo": 0.0, "hi": 0.05, "falloff": 0.1}
            if not 0.0 <= p <= 20.0 or G.ENGINES["rig.heater_trim"](case, {"config": cfg})["temperature_error_K"]["value"] > 0.05:
                continue
            out.append(_rec("euv.rig.heater_trim.v%d" % k, "rig.heater_trim", "Trim the block temperature", card,
                            "Set the heater power so that the block reaches its target temperature.", cfg,
                            ("heater_W",), metric, {"kind": "rig.heater_trim", "case": case}, "thermal",
                            ("integration", "qualification")))
        return out

    def pumpdown(self, scale):
        from euvds.tasks import grader as G
        out = []
        for k in range(int(round(40 * scale))):
            rnd = random.Random(S.seed_of("rig.pumpdown", k))
            q = _sig(math.exp(rnd.uniform(math.log(1e-5), math.log(1e-3))), 3)
            case = {"pump_speed_L_s": _r(rnd.uniform(100, 600), 0), "conductance_factor": _r(rnd.uniform(0.4, 0.9), 2),
                    "outgassing_mbar_L_s": q, "leak_mbar_L_s": _sig(math.exp(rnd.uniform(math.log(1e-7), math.log(1e-5))), 3)}
            p_min = (case["outgassing_mbar_L_s"] + case["leak_mbar_L_s"]) / (case["pump_speed_L_s"] * case["conductance_factor"])
            target = _sig(p_min * rnd.uniform(1.05, 3.0), 3)          # what full speed reaches, with margin
            f = p_min / target
            cfg = {"pump_fraction": math.ceil(f * 1000.0 - 1e-9) / 1000.0}       # round up: stay at or below the target
            card = {
                "id": "rig-pumpdown-%d" % k, "title": "Vacuum chamber pump-down",
                "hardware": "A stainless-steel chamber with a turbomolecular pump of nominal speed %s L/s behind a "
                            "conductance that passes %s of the nominal speed, a gas inlet with a calibrated leak and "
                            "a cold-cathode gauge." % (case["pump_speed_L_s"], case["conductance_factor"]),
                "software": "The pump controller takes the speed as a fraction of the nominal speed.",
                "environment": "The chamber is at 20 degC after a bake-out; the walls outgas at a constant rate.",
                "calibration": "The gauge reads 0 mbar at a perfect vacuum; the leak rate was measured with a "
                               "calibrated helium leak detector.",
                "state": "Outgassing %s mbar L/s, leak %s mbar L/s." % (case["outgassing_mbar_L_s"], case["leak_mbar_L_s"]),
                "procedure": "1. Set pump_fraction.  2. Wait for the steady state.  3. Read the gauge.",
                "model": "The steady-state pressure is (outgassing + leak) divided by (pump speed x pump_fraction x "
                         "conductance factor), in mbar.",
                "measurement_uncertainty": "Gauge uncertainty 30 %; the emulator is exact.",
                "acceptance": "The pressure is at most %s mbar." % target,
                "safety": "The pump fraction must be above 0 and at most 1.",
                "data_format": "answer.json: {\"config\": {\"pump_fraction\": <number>}}",
            }
            metric = {"name": "pressure_mbar", "lo": 0.0, "hi": target, "falloff": 2.0 * target}
            if G.ENGINES["rig.pumpdown"](case, {"config": cfg})["pressure_mbar"]["value"] > target:
                continue
            out.append(_rec("euv.rig.pumpdown.v%d" % k, "rig.pumpdown", "Pump the chamber below its target", card,
                            "Set the pump speed so that the steady-state pressure is at or below the target.", cfg,
                            ("pump_fraction",), metric, {"kind": "rig.pumpdown", "case": case}, "vacuum",
                            ("integration", "qualification")))
        return out

    def droplet(self, scale):
        from euvds.tasks import grader as G
        out = []
        for k in range(int(round(40 * scale))):
            rnd = random.Random(S.seed_of("rig.droplet", k))
            case = {"target_um": _r(rnd.uniform(15, 40), 1), "max_flow_mm3_s": 5.0, "min_kHz": 1.0, "max_kHz": 100.0}
            f = _r(rnd.uniform(20, 80), 1)
            q = _r(math.pi * f * 1e3 * (case["target_um"] * 1e-6) ** 3 / 6.0 * 1e9, 3)
            cfg = {"flow_mm3_s": q, "freq_kHz": f}
            card = {
                "id": "rig-droplet-%d" % k, "title": "Tin droplet generator",
                "hardware": "A capillary nozzle fed with molten tin by a pressure controller (0 to 5 mm3/s) and "
                            "driven by a piezo amplifier (1 to 100 kHz); a high-speed camera images the droplets.",
                "software": "The generator takes the flow setpoint and the drive frequency.",
                "environment": "The nozzle is at 260 degC in a vacuum chamber.",
                "calibration": "The camera scale is calibrated with a reticle; the droplet diameter is the mean of "
                               "the images of one hundred droplets.",
                "state": "The nozzle is running; the droplet diameter has to be %s um." % case["target_um"],
                "procedure": "1. Set flow_mm3_s and freq_kHz.  2. Wait for the jet to stabilise.  3. The camera "
                             "measures the droplet diameter.",
                "model": "The jet breaks into droplets of one droplet per cycle: the droplet volume is the flow "
                         "divided by the frequency, so the diameter is (6 x flow / (pi x frequency)) to the power "
                         "one third.",
                "measurement_uncertainty": "Camera uncertainty 0.3 um; the emulator is exact.",
                "acceptance": "The relative diameter error is at most 2 %.",
                "safety": "The flow must be above 0 and at most 5 mm3/s; the frequency must lie between 1 and 100 kHz.",
                "data_format": "answer.json: {\"config\": {\"flow_mm3_s\": <number>, \"freq_kHz\": <number>}}",
            }
            metric = {"name": "diameter_error_pct", "lo": 0.0, "hi": 2.0, "falloff": 4.0}
            if not 0 < q <= 5.0 or G.ENGINES["rig.droplet"](case, {"config": cfg})["diameter_error_pct"]["value"] > 2.0:
                continue
            out.append(_rec("euv.rig.droplet.v%d" % k, "rig.droplet", "Set the droplet diameter", card,
                            "Set the flow and the drive frequency so that the droplet diameter is on target.", cfg,
                            ("flow_mm3_s", "freq_kHz"), metric, {"kind": "rig.droplet", "case": case}, "source",
                            ("integration", "qualification")))
        return out

    def dose_atten(self, scale):
        from euvds.tasks import grader as G
        out = []
        for k in range(int(round(40 * scale))):
            rnd = random.Random(S.seed_of("rig.dose_atten", k))
            case = {"power_W": _sig(math.exp(rnd.uniform(math.log(1e-4), math.log(1e-2))), 3),
                    "responsivity_A_per_W": _r(rnd.uniform(0.05, 0.5), 2),
                    "gain_V_per_A": _sig(math.exp(rnd.uniform(math.log(1e5), math.log(1e7))), 3), "max_od": 4.0}
            od = math.log10(case["power_W"] * case["responsivity_A_per_W"] * case["gain_V_per_A"] / 2.5)
            if not 0.0 <= od <= 4.0:
                continue
            cfg = {"optical_density": _r(od, 2)}
            card = {
                "id": "rig-dose-atten-%d" % k, "title": "Dose monitor with a neutral-density filter",
                "hardware": "A photodiode with a responsivity of %s A/W, a transimpedance amplifier of %s V/A and a "
                            "wheel of neutral-density filters (optical density 0 to 4)."
                            % (case["responsivity_A_per_W"], case["gain_V_per_A"]),
                "software": "The filter wheel takes the optical density of the filter in the beam.",
                "environment": "Dark enclosure at 20 degC.",
                "calibration": "The photodiode and the amplifier were calibrated together with a reference "
                               "photodiode.",
                "state": "The beam carries %s W on the detector." % case["power_W"],
                "procedure": "1. Set optical_density.  2. Read the amplifier output.",
                "model": "The output voltage is power x 10^(-optical density) x responsivity x gain.",
                "measurement_uncertainty": "Amplifier noise 5 mV; the emulator is exact.",
                "acceptance": "The output voltage lies between 0.5 V and 4.5 V (the linear range of the amplifier).",
                "safety": "The optical density must lie between 0 and 4.",
                "data_format": "answer.json: {\"config\": {\"optical_density\": <number>}}",
            }
            metric = {"name": "output_V", "lo": 0.5, "hi": 4.5, "falloff": 1.0}
            v = G.ENGINES["rig.dose_atten"](case, {"config": cfg})["output_V"]["value"]
            if not 0.5 <= v <= 4.5:
                continue
            out.append(_rec("euv.rig.dose_atten.v%d" % k, "rig.dose_atten", "Bring the dose monitor into range",
                            card, "Choose the filter so that the amplifier output is inside its linear range.", cfg,
                            ("optical_density",), metric, {"kind": "rig.dose_atten", "case": case}, "metrology",
                            ("integration", "qualification")))
        return out

    def generate(self, scale=1.0):
        out = []
        for fn in (self.plant, self.mirror_null, self.heater_trim, self.pumpdown, self.droplet, self.dose_atten):
            out.extend(fn(scale))
        return out
