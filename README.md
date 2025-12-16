# evacuation-cad-assistant

Visual translation of building egress regulations into interactive geometry. It demonstrates how building regulation requirements can be translated from written code into visual and geometric logic. The goal is to reduce misinterpretation of design codes by allowing architects and engineers to reason about egress requirements through interactive graphics and simple guidance instead of regulatory text. The tool is based on core egress principles from the International Building Code (US), Approved Document B (UK), and Russian fire safety regulations, including exit count, travel distance, and exit independence. These requirements are visualized directly on a floor plan as reachability zones, separation constraints, and redundancy fields, making the intent of the regulations explicit and easier to apply during early-stage design.

## How to run

This is a standalone Python desktop application.
Requirements:
- Python 3.10+
Run with:
```bash
python stair_distance_app.py
