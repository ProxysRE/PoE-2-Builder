# PoE 2 Build Optimizer (DEV0.18)

Independent build exploration for Path of Exile 2, using mathematical screening and bounded combat simulations, not copied build guides.

See [Russian project documentation](README_RU.md) and [latest research checkpoint](DEV0.18_ANALYSIS_RU.md).

## Run
Python 3.11+ (standard library).
```sh
python restore_data.py
python -m unittest discover -v
python dev12_catalog.py
python dev12_weapon_screen.py
python dev12_routes.py
python dev12_synergy_bounds.py
python dev13_melee.py
python dev13_ablation.py
python dev14_forms.py
python dev15_weapon_sets.py
python dev16_utility.py
python dev17_charge_catalog.py
python dev17_spenders.py
python dev17_inhibitor_extend.py
python dev18_bows.py
python dev18_refine.py
python dev18_rods.py
python dev18_sensitivity.py
```

Source code is tracked directly. Large normalized data tables and historic calculation outputs are stored as checksum-verified compressed packs in `data/`; restore them once after checkout. The intermediate `parts/` and `mode_parts/` fragments are redundant with the normalized snapshots and not required for tests or recomputation.

The project is a research prototype. Screening scores/conditional bounds are not measured game DPS or proof of a globally optimal build. Gear cost needs actual market validation. Data sources and pinned revisions are recorded in [source_manifest.json](source_manifest.json); Path of Exile 2 and its game data belong to their respective rights holders. Path of Building community upstream data is attributed in the source manifest. No affiliation with GGG or Path of Building.

Weights: boss damage 60, mapping 60, survivability 20, affordability 25, comfort 25.
