"""Materials for the EUV lithography machine model."""
import bpy
from euvds.model import euvlib as L


def _floor_material():
    m = bpy.data.materials.new("Cleanroom_Floor_Tiles")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 0.6
    br.inputs["Row Height"].default_value = 0.6
    br.inputs["Mortar Size"].default_value = 0.006
    br.inputs["Mortar Smooth"].default_value = 0.1
    br.inputs["Color1"].default_value = (0.78, 0.80, 0.82, 1)
    br.inputs["Color2"].default_value = (0.74, 0.76, 0.79, 1)
    br.inputs["Mortar"].default_value = (0.30, 0.31, 0.33, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35
    m.diffuse_color = (0.76, 0.78, 0.80, 1)
    return m


def make():
    M = {}
    M["steel_vac"] = L.mat("Stainless_Vacuum", (0.70, 0.72, 0.75), 1.0, 0.32)
    M["steel_brushed"] = L.mat("Stainless_Brushed", (0.60, 0.62, 0.65), 1.0, 0.45)
    M["steel_dark"] = L.mat("Steel_DarkFrame", (0.15, 0.16, 0.18), 0.7, 0.5)
    M["alu"] = L.mat("Aluminium", (0.82, 0.83, 0.85), 1.0, 0.38)
    M["panel_white"] = L.mat("Enclosure_White", (0.86, 0.87, 0.88), 0.0, 0.32, coat=0.4)
    M["panel_grey"] = L.mat("Enclosure_Grey", (0.40, 0.42, 0.45), 0.0, 0.4)
    M["accent_blue"] = L.mat("Accent_Blue", (0.03, 0.16, 0.55), 0.1, 0.35)
    M["black"] = L.mat("Black_Plastic", (0.025, 0.025, 0.03), 0.0, 0.5)
    M["copper"] = L.mat("Copper", (0.85, 0.42, 0.22), 1.0, 0.3)
    M["gold"] = L.mat("Gold_Coated_Optic", (0.95, 0.72, 0.25), 1.0, 0.18)
    M["zerodur"] = L.mat("Zerodur_GlassCeramic", (0.55, 0.36, 0.16), 0.0, 0.10, coat=0.6)
    M["multilayer"] = L.mat("MoSi_Multilayer", (0.86, 0.92, 1.0), 1.0, 0.03)
    M["silicon"] = L.mat("Silicon_Wafer", (0.20, 0.24, 0.36), 0.9, 0.12)
    M["reticle"] = L.mat("Reticle_MoSi", (0.10, 0.12, 0.20), 0.9, 0.10)
    M["pellicle"] = L.mat("Pellicle_Membrane", (0.75, 0.85, 0.90), 0.0, 0.1, alpha=0.25)
    M["glass"] = L.mat("Viewport_Glass", (0.85, 0.93, 0.97), 0.0, 0.03, transmission=1.0, ior=1.5)
    M["znse"] = L.mat("ZnSe_Optic", (0.95, 0.75, 0.25), 0.0, 0.05, transmission=0.8, ior=2.4)
    M["tin"] = L.mat("Molten_Tin", (0.82, 0.83, 0.86), 1.0, 0.15)
    M["water_blue"] = L.mat("Cooling_Supply", (0.05, 0.25, 0.75), 0.0, 0.4)
    M["water_red"] = L.mat("Cooling_Return", (0.70, 0.10, 0.08), 0.0, 0.4)
    M["h2"] = L.mat("Hydrogen_Line", (0.85, 0.70, 0.10), 0.0, 0.4)
    M["cable"] = L.mat("Cable_Black", (0.04, 0.04, 0.045), 0.0, 0.6)
    M["cable_orange"] = L.mat("Fibre_Orange", (0.95, 0.40, 0.05), 0.0, 0.5)
    M["rubber"] = L.mat("Rubber", (0.06, 0.06, 0.06), 0.0, 0.8)
    M["label"] = L.mat("Label_Text", (0.02, 0.02, 0.02), 0.0, 0.6)
    M["warning"] = L.mat("Warning_Yellow", (0.95, 0.75, 0.05), 0.0, 0.5)
    M["foup"] = L.mat("FOUP_Shell", (0.80, 0.82, 0.85), 0.0, 0.25, alpha=0.6)
    M["rack"] = L.mat("Cabinet_Grey", (0.30, 0.32, 0.35), 0.3, 0.5)
    M["rack_dark"] = L.mat("Cabinet_Dark", (0.07, 0.075, 0.085), 0.2, 0.45)
    M["floor"] = _floor_material()
    M["subfab_floor"] = L.mat("Subfab_Concrete", (0.30, 0.30, 0.31), 0.0, 0.8)
    M["euv_ray"] = L.glow_mat("EUV_Beam_13p5nm", (0.45, 0.05, 1.0), 1.6, 0.95)
    M["euv_cone"] = L.glow_mat("EUV_LightCone", (0.45, 0.05, 1.0), 1.0, 0.16)
    M["co2_ray"] = L.glow_mat("CO2_DriveLaser_10p6um", (1.0, 0.03, 0.02), 1.6, 0.95)
    M["plasma"] = L.mat("Sn_Plasma", (1.0, 0.95, 0.9), 0.0, 0.5, emission=(0.85, 0.6, 1.0), strength=80.0)
    M["led_green"] = L.mat("LED_Green", (0.1, 0.9, 0.2), emission=(0.1, 1.0, 0.2), strength=4.0)
    M["led_red"] = L.mat("LED_Red", (0.9, 0.1, 0.1), emission=(1.0, 0.1, 0.1), strength=4.0)
    M["led_amber"] = L.mat("LED_Amber", (0.9, 0.6, 0.1), emission=(1.0, 0.6, 0.1), strength=4.0)
    M["screen"] = L.mat("HMI_Screen", (0.02, 0.05, 0.10), emission=(0.10, 0.35, 0.60), strength=1.5)
    return M
