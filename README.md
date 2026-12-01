# ASML job generator (v18)

Makes job files for an ASML PAS5500/300 stepper from a job description you build in a GUI:
masks and images on the reticle, where each image lands on the wafer, layers with dose, focus
and illumination, and alignment marks and strategies. It writes the stepper job as text and a
preview GDS of the exposed wafer for checking the layout.

| File | What |
|---|---|
| `asml18_gui.py` | The GUI (PyQt6). Start here. |
| `asml18.py` | The backend: model, job-file writer, preview GDS, mark correlation. Run it on its own (`python asml18.py`) and its `main()` writes a job as a script, using `ASMLens.gds`: `example_script.txt` and `.gds` beside it |
| `lens01c2R15.asmlj` | An example job (a lens exposed at 15° rotations) |
| `ASMLens.gds`, `UtilCopy.gds` | The reticle layouts the example uses |
| `solaris/` | `asmlimport`: compiles job texts on the PAS5500's Solaris workstation, from the command line or a small window (see `solaris/README.txt`) |

## Install

Python 3.12 or newer, in a virtual environment in the repo folder:

```
python3 -m venv .venv                   # Windows: py -3 -m venv .venv
.venv/bin/pip install PyQt6 matplotlib gdstk numpy pillow
                                        # Windows: .venv\Scripts\pip install ...
```

On Windows, use the python.org Python (`py`): a Python bundled with another program (FreeCAD,
for example) may ship its own Qt that PyQt6 cannot load.

## Run

```
.venv/bin/python asml18_gui.py          # Windows: .venv\Scripts\python asml18_gui.py
```

In VS Code, select the `.venv` interpreter (Python: Select Interpreter). The workspace settings
make Code Runner use it instead of the file's `#!` line, which does not work on Windows.

The [manual](docs/manual.md) explains every tab, the outputs, rotated layers, running the
jobs on the stepper and writing a job as a script.

Open `lens01c2R15.asmlj` (File > Open) to see a complete job. Then work through the tabs from
left to right:

| Tab | What you set |
|---|---|
| Cell | Wafer size, cell size, edge clearances, coverage rules |
| Image | Masks (reticle GDS files) and the images on them: size and position on the reticle |
| Pattern | Where each image is placed on the wafer: grid, manual points, CSV or a short Python expression |
| Layer | Layers: rotation, NA, sigma, illumination |
| Alignment | Combine zero + first layer; alignment marks, the strategies that use them, and which layer aligns with which strategy |
| Process | Per layer: the exposures (image, dose, focus) and the leveling methods |

**Show Graphics** draws the wafer and mask layouts as you edit.

## Output

Save the job first: its name is the base for everything written next to it.

- **Generate Job** writes `<name>.txt`. A job with rotated layers writes one file per rotation,
  `<name>_<angle>deg.txt`.
- **Generate GDS** writes `<name>.gds`, the exposed wafer as a layout for checking. Layers 900-902
  hold the wafer outline, the alignment-mark shapes and mark-location crosses.
- **Correlate Marks** checks that each rotated mark lines up with the stepper's unrotated
  alignment mark, and writes a montage `<name>_correlation.png`.

The `.txt` files are job sources. Compile them on the stepper's own workstation with
`pas_recipe_import` before the stepper can use them. `solaris/` has a tool that makes that
easier (manual, section 13).

## Fixed 2026-12-01

These were found while using the generator on a PAS5500. They are fixed here the same way as in
a Java port of this generator (not public), and the job files now match that port's byte for
byte (see Testing). If you made jobs with an earlier version, check them for these:

1. **Cell settings were ignored.** The job always got 22 mm cells, 3 mm edge exclusion, 2x2 dies,
   minimum 1, whatever the Cell tab said, and die stepping always used a 22 mm grid. Now GENERAL
   and the stepping use the Cell tab.
2. **Layer 0 (the alignment marks) always used conventional NA 0.57, sigma 0 / 0.5**, which the
   stepper can reject with a sigma range error. It now takes the illumination of the job's first
   layer.
3. **Rotated jobs combined layer 0 in every rotation.** With "Combine zero + first layer" on,
   each aligned rotation job also asked for the mark reticle, exposed layer 0 and did not align.
   Now only the job that holds the first layer combines. The first layer may be rotated:
   layer 0 then goes down at the same angle, and Correlate Marks judges each layer against the
   angle its marks were exposed at.
4. **A strategy whose marks all use custom images crashed** generation ("PM image not
   initialised"). Layer 0's PM image is now made whenever a job needs it.
5. **Strategy usage (A/N) and the per-layer leveling methods** were saved but never written. They
   now reach the job.
6. **Where a placed image lands.** A pattern point puts the image's origin on the wafer, so the
   image centre lands at `point - (origin - shift)`; the origin defaults to the shift. Before,
   the job used `point - origin` with a default origin of (0, 0), its preview `point - origin +
   shift`, and the dies check the bare point, so the three could disagree. Now all three use the
   centre (the job's die and cell shift change for images with an explicit origin).
7. **Rotated layers in the preview** now turn as a whole about the wafer centre, as the wafer does
   on the stepper. Before, each field turned about its own placement point.
8. **Mark correlation** reported a perfect mark as dTheta = +-0.02 when two angles scored the same:
   angles are now exact and a tie goes to the smaller angle.

## Known issues

- The separate marks job is unfinished: marks are stepped as plain placements.
- Very large masks (a reticle with billions of placed instances, such as a full lens) cannot be
  flattened. Pick a sub-cell or set an area window on the mask.
- Correlation of a pre-rotated mark can still report dTheta = -0.02 with score 0.98 where an
  exact match is expected: the rasteriser fills every pixel an edge touches, so a turned
  polygon's raster is never exact.

## Testing

`tests/compare_java.py` runs this generator and the Java port on the same jobs and diffs every job
file; `tests/compare_gds.py` compares the preview GDS layer by layer. `tests/make_fixes_job.py`
writes two jobs that exercise the fixes the example jobs do not. Both comparisons need the Java
port checked out and built, so they are for its maintainer; see the scripts' headers.

## Illumination limits (PAS5500, annular)

The job editor on the tool limits annular sigma outer by NA: 0.302-0.900 at NA 0.57, narrowing
at lower NA (0.370-0.900 at NA 0.40) and at higher NA (0.302-0.814 at NA 0.63). Values outside
are rejected.

## License

Apache License 2.0: see [LICENSE](LICENSE) and [NOTICE](NOTICE). You may use, copy, modify and
share it, including in other products; keep the notices and mark the files you change.
