#!/usr/bin/env python3
"""Write tests/fixes.asmlj and tests/fixes_custom_marks.asmlj: jobs that exercise the fixed
bugs the example jobs do not, for tests/compare_java.py. fixes.asmlj is the Java port's
aligned scenario (s3_aligned) with:

- cell: 20 x 25 mm cells, 1.5 mm edge exclusion, 1 x 2 dies, min 1, own PM reticle (fix 1)
- an image with an explicit origin away from its shift (fix 7)
- the first layer annular, so layer 0 must follow it (fix 10)
- layer 2 bound with usage "N" and leveling G / L / N (fixes 5, 6)
- a second strategy whose marks all use a custom image, no generated PM mark (fix 2)
- zero + first combined, so the job must still say COMBINE_ZERO_FIRST "N" (fix 9)

No mask GDS: job text needs none.

    python tests/make_fixes_job.py [~/dev/asml]
"""
import json
import os
import sys

asml = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/dev/asml")
with open(os.path.join(asml, "src/test/resources/scenarios/s3_aligned.asmlj"), encoding="utf-8") as fh:
    d = json.load(fh)

d["cell"].update(cell_x=20.0, cell_y=25.0, edge_excl=1.5, dies_x=1, dies_y=2, min_dies=1,
                 pm_reticle="mypm*", combine_zero_first=True)
for m in d["masks"]:
    m["gds_file"] = ""
for i in d["images"]:
    if i["id"] == "pads":
        i["origin_x"], i["origin_y"] = -5.5, -6.5          # shift is (-6, -6)
d["layers"][0].update(illume="Annular", na=0.57, sigma_in=0.4, sigma_out=0.7)

d["marks"] += [{"id": f"C{k}", "image_id": "piece1", "x": x, "y": y}
               for k, (x, y) in enumerate([(-30, 5), (30, 5), (5, -30), (5, 30)], 1)]
d["alignments"].append({"name": "cust", "required": 4, "mark_ids": ["C1", "C2", "C3", "C4"]})
d["layer_process"] = {
    "1": {"strategy_id": "def4"},      # dropped: layer 1 is combined with layer 0
    "2": {"strategy_id": "def4", "strategy_usage": "N", "level_z": "G", "level_rx": "L", "level_ry": "N"},
    "3": {"strategy_id": "cust"},
}

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "fixes.asmlj"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(d, fh, indent=1)

# fixes_custom_marks.asmlj: no generated PM mark anywhere, so nothing builds the PM image
# before layer 0 needs it (fix 2: this crashed with "PM image not initialised")
d["marks"] = [m for m in d["marks"] if m["image_id"] != "PM (generated)"]
d["alignments"] = [a for a in d["alignments"] if a["name"] == "cust"]
d["layer_process"] = {"2": {"strategy_id": "cust"}, "3": {"strategy_id": "cust"}}
d["cell"]["combine_zero_first"] = False
with open(os.path.join(here, "fixes_custom_marks.asmlj"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(d, fh, indent=1)
# fixes_rotated.asmlj: the port's s2 (zero + first combined, later layers aligned to the PM
# marks) with every layer at 15 deg: layer 0 goes down at 15 deg with the first layer, so
# the 15 deg aligned layers find the PM marks straight (correlation: PM@nominal, PASS)
with open(os.path.join(asml, "src/test/resources/scenarios/s2_aligned_combined.asmlj"), encoding="utf-8") as fh:
    r = json.load(fh)
for m in r["masks"]:
    m["gds_file"] = ""
for l in r["layers"]:
    l["rotation"] = 15.0
with open(os.path.join(here, "fixes_rotated.asmlj"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(r, fh, indent=1)
print("wrote tests/fixes.asmlj, tests/fixes_custom_marks.asmlj, tests/fixes_rotated.asmlj")
