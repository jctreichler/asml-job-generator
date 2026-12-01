# ASML job generator (v18)

Makes job files for an ASML PAS5500/300 stepper from a job description you build in a GUI:
masks and images on the reticle, where each image lands on the wafer, layers with dose, focus
and illumination, and alignment marks and strategies. It writes the stepper job as text and a
preview GDS of the exposed wafer for checking the layout.

| File | What |
|---|---|
| `asml18_gui.py` | The GUI (PyQt6). Start here. |
| `asml18.py` | The backend: model, job-file writer, preview GDS, mark correlation |
| `lens01c2R15.asmlj` | An example job (a lens exposed at 15° rotations) |
| `ASMLens.gds`, `UtilCopy.gds` | The reticle layouts the example uses |

## Install

Python 3.12 and:

```
python3.12 -m pip install PyQt6 matplotlib gdstk numpy pillow
```

## Run

```
python3.12 asml18_gui.py
```

Open `lens01c2R15.asmlj` (File > Open) to see a complete job. Then work through the tabs from
left to right:

| Tab | What you set |
|---|---|
| Cell | Wafer size, cell size, edge clearances, coverage rules, combine layer 0 with layer 1 |
| Image | Masks (reticle GDS files) and the images on them: size and position on the reticle |
| Pattern | Where each image is placed on the wafer: grid, manual points, CSV or a short Python expression |
| Layer | Layers: rotation, NA, sigma, illumination, and the exposures (image, dose, focus) |
| Alignment | Alignment marks and the strategies that use them |
| Process | Which strategy each layer aligns with, leveling methods |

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
`pas_recipe_import` before the stepper can use them.

## Known issues in this version

Found while using it on a PAS5500. Check your job files for these, or edit the job on the tool:

1. **Cell settings are ignored.** The job file always gets the defaults (22 mm cells, 3 mm edge
   exclusion, 2x2 dies, minimum 1, ...), whatever the Cell tab says. Die stepping always uses a
   22 mm grid.
2. **Layer 0 (the alignment marks) always uses conventional NA 0.57, sigma 0 / 0.5**, whatever
   the other layers use. The stepper can reject that with a sigma range error. Setting
   illumination to *Default* (the stepper's own setting) on every layer avoids this, but layer 0
   must still be changed on the tool.
3. **Rotated jobs combine layer 0 in every rotation.** With "combine layer 0 with layer 1" on, each
   aligned rotation job also exposes layer 0. It then asks for the mark reticle and does not
   align. Only the first (unaligned) job should combine. Turn the combination off on the tool
   for the aligned jobs.
4. A strategy whose marks all use custom images (no generated PM mark) can crash generation.
5. Strategy usage (A/N) and the per-layer leveling methods are saved but not written; the job
   always gets `"A"` and `"D"`.
6. The preview can place an image differently from the job file when the image's origin is not
   at its centre, and it turns rotated fields about their own centre instead of the wafer centre.
   Trust the job file.
7. The separate marks job is unfinished: marks are stepped as plain placements.

## Illumination limits (PAS5500, annular)

The job editor on the tool limits annular sigma outer by NA: 0.302-0.900 at NA 0.57, narrowing
at lower NA (0.370-0.900 at NA 0.40) and at higher NA (0.302-0.814 at NA 0.63). Values outside
are rejected.
