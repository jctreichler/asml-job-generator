#!/usr/bin/env python3
"""Run mark correlation headless on .asmlj jobs and print one line per mark, for checking
fix 3 (a perfect mark reports dTheta 0.000) against the Java port's results.

    python tests/correlate.py job.asmlj [...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare_java   # noqa: E402  (stubs PyQt6, imports the backend)
import json           # noqa: E402
import types          # noqa: E402

asml18, asml18_gui = compare_java.asml18, compare_java.asml18_gui

for job in sys.argv[1:]:
    with open(job, encoding="utf-8") as fh:
        d = json.load(fh)
    base = os.path.dirname(os.path.abspath(job))
    for m in d.get("masks", []):
        if m.get("gds_file") and not os.path.isabs(m["gds_file"]):
            m["gds_file"] = os.path.normpath(os.path.join(base, m["gds_file"]))
    asml18._pm_cell = asml18._pm_mask = asml18._pm_image = None
    state = asml18_gui._deserialize_state(d)
    wafer = asml18_gui.MainWindow._build_wafer(types.SimpleNamespace(_state=state))
    print(os.path.basename(job))
    for r in wafer.correlate_marks():
        print("  ", r)
