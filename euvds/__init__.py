"""EUV design system: a design toolchain for an EUV lithography scanner.

euvds.model       the parametric 3D model of the scanner design point (Blender scripts, the
                  .blend, the .glb, the renders and the uncertainty register)
euvds.budgets     the error-budget engine, the budget definitions and the delivered results
euvds.gym         the fault-injecting training environment built on the budgets
euvds.knowledge   requirements, failure modes, sim-to-real residuals and design rules, each
                  with its source and its verification level
euvds.design      the design point: its requirements and the gate that checks the budgets
                  against them
euvds.project     the single entry point behind run_all.py

Everything is pure Python + numpy except euvds.model, which needs Blender 4.2 LTS.
"""
__version__ = "0.1.0"
