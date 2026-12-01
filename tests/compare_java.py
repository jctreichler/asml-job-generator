#!/usr/bin/env python3
"""Compare this generator's job files with the Java port's (~/dev/asml), which fixed the
bugs listed in README "Known issues" and is tested on the PAS5500.

Runs the Python backend headless (PyQt6 stubbed; only the GUI's _build_wafer is used) and
the Java CLI over the same .asmlj files, then diffs every job .txt. Needs gdstk and numpy,
a JDK 21+ (JAVA_HOME, else java on the PATH), and the Java port compiled with its classpath:

    cd ~/dev/asml && mvn -q compile dependency:build-classpath -Dmdep.outputFile=target/cp.txt
    python tests/compare_java.py [--asml ~/dev/asml] [--out DIR] [job.asmlj ...]

With no jobs given it runs the Java port's golden scenarios and its examples.
Exit status 0 when every job file matches.
"""
import argparse
import difflib
import json
import os
import subprocess
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)


class _Stub:
    def __init__(self, *a, **k): pass
    def __call__(self, *a, **k): return _Stub()
    def __getattr__(self, name): return _Stub()


def _stub_module(name):
    m = types.ModuleType(name)
    m.__getattr__ = lambda attr: type(attr, (_Stub,), {})
    sys.modules[name] = m


for _n in ("PyQt6", "PyQt6.QtCore", "PyQt6.QtGui", "PyQt6.QtWidgets",
           "matplotlib.backends.backend_qtagg"):
    _stub_module(_n)

import asml18       # noqa: E402
import asml18_gui   # noqa: E402


def run_python(job: str, out_dir: str) -> None:
    with open(job, encoding="utf-8") as fh:
        d = json.load(fh)
    base = os.path.dirname(os.path.abspath(job))
    for m in d.get("masks", []):
        if m.get("gds_file") and not os.path.isabs(m["gds_file"]):
            m["gds_file"] = os.path.normpath(os.path.join(base, m["gds_file"]))
    state = asml18_gui._deserialize_state(d)
    asml18._pm_cell = asml18._pm_mask = asml18._pm_image = None
    wafer = asml18_gui.MainWindow._build_wafer(types.SimpleNamespace(_state=state))
    os.makedirs(out_dir, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(out_dir)
    try:
        wafer.write_file(os.path.splitext(os.path.basename(job))[0], write_job=True)
    finally:
        os.chdir(cwd)


def run_java(asml: str, job: str, out_dir: str, gds: bool = False) -> None:
    with open(os.path.join(asml, "target", "cp.txt"), encoding="utf-8") as fh:
        cp = os.path.join(asml, "target", "classes") + os.pathsep + fh.read().strip()
    os.makedirs(out_dir, exist_ok=True)
    jh = os.environ.get("JAVA_HOME")
    java = os.path.join(jh, "bin", "java") if jh else "java"   # the port needs Java 21+
    subprocess.run([java, "-cp", cp, "asml.Main", os.path.abspath(job), "-o", out_dir] + ([] if gds else ["--no-gds"]),
                   check=True, stdout=subprocess.DEVNULL)


def strip_gds(job: str, out_dir: str) -> str:
    """A copy of the job with every mask's gds_file emptied."""
    with open(job, encoding="utf-8") as fh:
        d = json.load(fh)
    for m in d.get("masks", []):
        m["gds_file"] = ""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, os.path.basename(job))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    return path


def texts(d: str) -> dict:
    out = {}
    for f in sorted(os.listdir(d)):
        if f.endswith(".txt"):
            with open(os.path.join(d, f), encoding="utf-8", newline="") as fh:
                out[f] = fh.read()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="*")
    ap.add_argument("--asml", default=os.path.expanduser("~/dev/asml"))
    ap.add_argument("--out", default=None, help="keep outputs here (default: a temp dir)")
    ap.add_argument("--diff", type=int, default=20, help="diff lines shown per file")
    a = ap.parse_args()
    jobs = a.jobs or (
        [os.path.join(a.asml, "src/test/resources/scenarios", f)
         for f in sorted(os.listdir(os.path.join(a.asml, "src/test/resources/scenarios")))]
        + [os.path.join(a.asml, "examples", f) for f in ("lens360.asmlj", "lens360_dithered.asmlj", "lensasi.asmlj")])
    out = a.out or tempfile.mkdtemp(prefix="asml-compare-")
    bad = 0
    for job in jobs:
        stem = os.path.splitext(os.path.basename(job))[0]
        py_dir, java_dir = os.path.join(out, stem, "python"), os.path.join(out, stem, "java")
        try:
            try:
                run_python(job, py_dir)
            except ValueError as e:
                if "too large to flatten" not in str(e):
                    raise
                # a reticle this generator cannot flatten (the lens plates): job text needs
                # no geometry, so compare both sides with the masks' GDS left out
                job = strip_gds(job, os.path.join(out, stem))
                print(f"{stem}: mask too large for Python to flatten; comparing without mask GDS")
                run_python(job, py_dir)
        except Exception as e:      # a crash is a result too
            print(f"{stem}: python FAILED: {type(e).__name__}: {e}")
            bad += 1
            continue
        run_java(a.asml, job, java_dir)
        p, j = texts(py_dir), texts(java_dir)
        if p.keys() != j.keys():
            print(f"{stem}: job files differ: python only {sorted(p.keys() - j.keys())},"
                  f" java only {sorted(j.keys() - p.keys())}")
            bad += 1
        diffs = [f for f in sorted(p.keys() & j.keys()) if p[f] != j[f]]
        print(f"{stem}: {len(p.keys() & j.keys()) - len(diffs)}/{len(p.keys() | j.keys())} job files identical")
        for f in diffs:
            bad += 1
            lines = list(difflib.unified_diff(j[f].splitlines(), p[f].splitlines(),
                                              f"java/{f}", f"python/{f}", n=1, lineterm=""))
            print("\n".join(lines[:a.diff]) + (f"\n  ... {len(lines) - a.diff} more" if len(lines) > a.diff else ""))
    print(f"outputs: {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
