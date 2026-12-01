#!/usr/bin/env python3
"""Compare this generator's preview GDS with the Java port's, per GDS layer: the area of the
XOR of the two flattened layers (um^2) at 1 nm precision; a layer passes when the XOR is
under 1 ppm of its area. Checks fixes 7 and 8 (where a placed and rotated field lands in the
preview). Slow on large masks (the ExShan scenarios): use the lens ones (s4, s5).

    python tests/compare_gds.py [--asml ~/dev/asml] job.asmlj [...]
"""
import argparse
import os
import sys
import tempfile

import gdstk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare_java   # noqa: E402

asml18 = compare_java.asml18


def python_gds(job, out):
    import json
    import types
    with open(job, encoding="utf-8") as fh:
        d = json.load(fh)
    base = os.path.dirname(os.path.abspath(job))
    for m in d.get("masks", []):
        if m.get("gds_file") and not os.path.isabs(m["gds_file"]):
            m["gds_file"] = os.path.normpath(os.path.join(base, m["gds_file"]))
    asml18._pm_cell = asml18._pm_mask = asml18._pm_image = None
    state = compare_java.asml18_gui._deserialize_state(d)
    wafer = compare_java.asml18_gui.MainWindow._build_wafer(types.SimpleNamespace(_state=state))
    os.makedirs(out, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(out)
    try:
        lib = wafer.write_file("p", write_job=False)
    finally:
        os.chdir(cwd)
    return lib


def layers(lib, top="top"):
    cell = next(c for c in lib.top_level() if c.name == top)
    by = {}
    for p in cell.get_polygons():
        by.setdefault(p.layer, []).append(p)
    return by


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="+")
    ap.add_argument("--asml", default=os.path.expanduser("~/dev/asml"))
    a = ap.parse_args()
    bad = 0
    for job in a.jobs:
        stem = os.path.splitext(os.path.basename(job))[0]
        out = tempfile.mkdtemp(prefix="asml-gds-")
        py = layers(python_gds(job, os.path.join(out, "python")))
        compare_java.run_java(a.asml, job, os.path.join(out, "java"), gds=True)
        jfile = next(f for f in os.listdir(os.path.join(out, "java")) if f.endswith(".gds"))
        jv = layers(gdstk.read_gds(os.path.join(out, "java", jfile), unit=1e-6))
        print(f"{stem}:")
        for ly in sorted(set(py) | set(jv)):
            pa = gdstk.boolean(py.get(ly, []), [], "or", precision=1e-3)
            ja = gdstk.boolean(jv.get(ly, []), [], "or", precision=1e-3)
            xor = gdstk.boolean(pa, ja, "xor", precision=1e-3)
            area = sum(p.area() for p in xor)
            ref = sum(p.area() for p in ja) or 1.0
            pyarea = sum(p.area() for p in pa)
            if ly == 100:
                # field outlines: the Java port draws them wider on purpose (700 um margin
                # against this generator's 500), so only check that they grew
                ok, note = ref > pyarea, "ok (outline margin 700 vs 500 um)"
            else:
                ok, note = area <= 1e-6 * ref + 1.0, "ok"
            bad += not ok
            print(f"   layer {ly:4d}: python {pyarea:14.1f}  java {ref:14.1f}"
                  f"  xor {area:10.1f} um^2  {note if ok else 'DIFFERENT'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
