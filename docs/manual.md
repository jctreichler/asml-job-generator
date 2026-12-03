# ASML job generator: user manual

This manual covers version 18 of the generator (`asml18.py`, `asml18_gui.py`) for the ASML
PAS5500/300 stepper. The [README](../README.md) covers installing it and lists known issues.

Contents

1. [What the generator does](#1-what-the-generator-does)
2. [Ideas you need first](#2-ideas-you-need-first)
3. [A first look: the example job](#3-a-first-look-the-example-job)
4. [Cell tab](#4-cell-tab)
5. [Image tab: masks and images](#5-image-tab-masks-and-images)
6. [Pattern tab: where images go](#6-pattern-tab-where-images-go)
7. [Layer tab](#7-layer-tab)
8. [Alignment tab](#8-alignment-tab)
9. [Process tab: exposures and leveling](#9-process-tab-exposures-and-leveling)
10. [Graphics window](#10-graphics-window)
11. [Generating: jobs, GDS, mark correlation](#11-generating-jobs-gds-mark-correlation)
12. [Rotated layers](#12-rotated-layers)
13. [On the stepper](#13-on-the-stepper)
14. [Writing a job as a script](#14-writing-a-job-as-a-script)
15. [The .asmlj file](#15-the-asmlj-file)
16. [Troubleshooting](#16-troubleshooting)

---

## 1. What the generator does

You describe a wafer exposure: which reticles you use, which rectangular *images* on them you
expose, where each image lands on the wafer, at what dose and focus, on which layers, and how each
layer aligns. The generator writes:

- **Stepper job files** (`.txt`): the PAS5500's job text, which you compile on the stepper's
  workstation (section 13).
- **A preview GDS**: the wafer as it would be exposed, with the real mask geometry placed and
  rotated. Open it in KLayout or any other GDS viewer to check the job before you spend wafer
  time.
- **A mark correlation report** (optional): whether each alignment mark the job depends on will
  be found by the stepper's alignment sensor, especially on rotated layers.

You can build a job in the GUI and save it as an `.asmlj` file, or write it as a Python script
(section 14).

## 2. Ideas you need first

**Units and scale.** Everything you type is in **millimetres at wafer scale**: image sizes,
shifts, origins, placements, mark positions. The PAS5500 reduces 4x, so the reticle carries
everything four times larger; the job file applies that factor itself. Draw your mask GDS at
**wafer scale, in µm** (1 GDS unit = 1 µm): the lens in the example reticle `ASMLens.gds` is a
cell about 22 x 27 mm across.

**Mask.** One reticle: a GDS file, the cell on it, which GDS layers it was made from, and the
reticle's **bar code** (its ID on the stepper).

**Image.** A rectangle on a mask that the stepper exposes as one field: its **size** and its
**shift**, the position of its centre in the mask cell's coordinates. The stepper's blades
mask off everything else on the reticle.

**Origin.** The point of an image that a placement puts on the wafer. By default it is the image
centre (the shift), so a placement at (x, y) puts the image centre at (x, y). You can move it
anywhere convenient: for example to a design's own reference point, so that several images cut
from one design land together when placed at the same point.

**Placement (pattern).** A list of points on the wafer, one per exposure of an image. Every image
has its own list. Where the image centre lands for a point p:

    centre = p - (origin - shift)

**Layer.** One exposure step of the job: a set of exposures (image, dose, focus) sharing one
illumination setting, one rotation and one alignment. A layer's ID is a name you choose ("1",
"2", "metal", ...). Avoid "0": the generator uses layer 0 for alignment marks.

**Layer 0 and alignment marks.** A layer that aligns needs marks already on the wafer. The
stepper's primary alignment mark (PM) normally comes from ASML's COMBI reticle (bar code
`4544020*`). When any layer aligns, the generator adds a layer 0 that exposes the PM marks.
With **Combine zero + first layer**, layer 0 and your first layer are exposed in the same pass,
so the first layer is unaligned and the marks land with it.

**Strategy.** A named set of marks plus how many of them the stepper must find. A layer aligns
by being bound to a strategy.

**Rotation.** A layer can be rotated: the stepper's prealigner turns the wafer before exposing.
One job can hold only one wafer rotation, so the generator writes one job per rotation angle
(section 12).

**Cells and dies.** The stepper thinks of the wafer as a grid of cells (22 x 22 mm by
default). Each placement is written as a cell number plus a shift within that cell. The cell
and die settings also decide which placements near the wafer edge the stepper will expose
(section 4).

## 3. A first look: the example job

1. Start the GUI (README: Run).
2. **File > Open** `lens01c2R15.asmlj` from the repo folder. It uses `ASMLens.gds` and
   `UtilCopy.gds` beside it.
3. Click **Show Graphics**. The **Wafer Layout** tab shows a 100 mm wafer with a lens exposed
   in wedges at 15 degree steps, and alignment marks around the edge. Click the **Image** tab in
   the main window and the graphics switch to **Mask Layout**, showing where each image sits on
   its mask.
4. Look through the tabs left to right. The rest of this manual follows the same order.

The example exposes three lens images (`outer`, `mid`, `inner`) from one reticle on layers
rotated 0, 15, 30, ... degrees. It uses mark images `m0`, `m15`, ... from a second reticle,
each drawn pre-rotated, so that the stepper sees them straight once the prealigner has turned
the wafer.

## 4. Cell tab

Wafer and grid settings, written to the job's GENERAL section.

| Field | Meaning |
|---|---|
| Wafer size | 4, 6 or 8 inch. 4 and 6 inch have a flat, 8 inch a notch |
| Cell size (mm) | The stepper's cell grid, X and Y. Placements are written as a cell plus a shift within it, so the grid only changes how they are written, not where images land |
| Round edge clearance (mm) | Clearance to the round wafer edge |
| Flat edge clearance (mm) | Clearance to the flat |
| Edge exclusion (mm) | The band at the wafer edge where the generator's dies rule (below) refuses placements |
| Dies per cell, Minimum dies per cell | The dies rule. Each field is split into X x Y sub-dies; a placement is exposed only if at least *minimum* of their centres lie inside the wafer less the edge exclusion. Minimum 0 is the loosest: the field only has to touch that area |
| Cover mode | `W`, whole wafer |
| Placement mode | Written to the job's PLACEMENT_MODE. `O` (origin) is what all the jobs here use |
| Prealign method | `STANDARD`, or `NONE` |
| Output file name | Not used: outputs are named after the saved `.asmlj` file |
| PM reticle ID | The reticle the generated PM marks come from. Default `4544020*`, the COMBI plate |

The dies rule is checked when you generate. A placement that fails it gets a dialog that lists
it and offers two fixes:

- **Move Placements**: moves each failing image inward, along the line to the wafer centre, to
  the nearest position that passes.
- **Adjust Limit**: lowers *Minimum dies per cell* just enough to accept them all.

Fields near the edge: the stepper also applies its own round edge clearance. Keep alignment
marks inside the wafer radius less the larger of round edge clearance and edge exclusion
(for example 48 mm on a 100 mm wafer with a 2 mm clearance).

## 5. Image tab: masks and images

### Masks

**Add** opens the mask dialog:

| Field | Meaning |
|---|---|
| Mask ID | Your name for it; images refer to it |
| Bar Code | The reticle ID written to the job (upper-cased). On the PAS5500 it is a search pattern: `CNF*` matches any reticle whose ID starts with CNF. The actual plate is chosen in Batch Control at run time, and its ID must match the pattern, so write either the plate's full ID or a pattern that covers it (`CNF*` for `CNFLENS1`) |
| GDS File | **Browse...** for the file |
| Cell Name | The cell that holds the mask layout; the list fills from the file |
| Layer Selection | The GDS layers the reticle was made from. **All On / All Off**. Unticked layers are ignored |
| Limit to Area | For a cell too large to load whole (a full reticle with millions of repeated shapes): only geometry inside the window x0, y0 to x1, y1 (cell coordinates) is used |

A job's mask paths are stored relative to the `.asmlj` when the GDS file is in the same folder
or below it, so a job and its masks can be moved together.

### Images

**Add** opens the image dialog:

| Field | Meaning |
|---|---|
| Image ID | Your name for it (upper-cased in the job) |
| Mask | Which mask it is cut from |
| Size (mm) | Width and height at wafer scale |
| Shift (mm) | The image centre in the mask cell's coordinates |
| Origin (mm) | The point a placement puts on the wafer. Follows the shift until you change it |

**Copy** duplicates an image (useful for the same field at a different shift).

Leave about 0.75 mm between images on one reticle at wafer scale (3 mm on the reticle), so the
blades can sit in the chrome between them. The stepper does not enforce this: images can be
closer if you choose, but then parts of the neighbouring images print at the edges of the field.

## 6. Pattern tab: where images go

Pick an image at the top; its placements are edited below. Each image has its own pattern.

**Stepping** sets the grid pitch the interactive grid and the default code use:
**Cell size** (the Cell tab's), **Image size**, or **Custom** X and Y.

**Point input mode**:

- **Interactive grid.** The wafer drawn with a grid at the stepping pitch. Click or drag across
  cells to select or deselect them; each selected cell centre becomes a placement.
- **Python expression.** Any short Python that produces a list of points, then **Evaluate**.
  **Reset to default** writes a starting script (a full-wafer grid inside the edge exclusion).
  Either a single expression that returns a list, or statements that assign the list to
  `result` (or `points`). A point can be `(x, y)`, `[x, y]`, `{"x": x, "y": y}` or `Point(x, y)`.
  Only `math` and `numpy` (as `np`) can be imported; `range`, `zip`, `enumerate`, `min`, `max`,
  `round` and the like are available. Examples:

  ```python
  [(x, 0.0) for x in range(-40, 41, 10)]          # a row every 10 mm
  ```

  ```python
  r = 47.5                                          # 24 points on a 47.5 mm circle
  result = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
            for a in range(0, 360, 15)]
  ```

- **CSV file.** A file with x, y in the first two columns (mm), one point per row. Rows that
  are not two numbers (a header, say) are skipped.

The counter below shows how many points the image has.

## 7. Layer tab

| Field | Meaning |
|---|---|
| Layer ID | Your name for the layer (not "0", see section 2) |
| Rotation (degrees) | Wafer rotation for this layer (section 12) |
| NA | Numerical aperture |
| sigma inner, sigma outer | Illumination fill. Inner is not used (or written) for conventional |
| Illumination | Conventional, Annular, Quadrupole, or **Default** |

**Default** writes NA and sigmas as -1: the stepper uses its own setting, which you can see and
change per image in Batch Control. It is the safe choice. Explicit values must be within the
tool's limits or Batch Control rejects the job with a sigma range error. On the PAS5500 we use,
annular sigma outer is limited by NA:

| NA | 0.40 | 0.45 | 0.48 | 0.50 | 0.55 | 0.57 | 0.60 | 0.63 |
|---|---|---|---|---|---|---|---|---|
| sigma outer min | 0.370 | 0.329 | 0.308 | 0.305 | 0.303 | 0.302 | 0.302 | 0.302 |
| sigma outer max | 0.900 | 0.900 | 0.900 | 0.900 | 0.900 | 0.900 | 0.855 | 0.814 |

Layer 0 (the marks) uses the illumination of the job's first layer.

## 8. Alignment tab

Work top to bottom: marks, then strategies, then bindings.

**Combine zero + first layer.** Exposes layer 0 (the marks) with the first layer, in one
unaligned pass, for the first exposure on a bare wafer. The first layer then cannot be bound to
a strategy (a binding is dropped, and the hint says which layer is affected). Later layers in
the same job can still align to the marks.

- Layer 0 goes into the job that holds the first layer, so it takes that layer's rotation:
  with the first layer at 15 degrees, the marks go down turned by 15 degrees too, and later
  15 degree layers find them straight.
- In a rotated set, only the job that holds the first layer combines (in the example, the 0
  degree job). The jobs at other angles align to the marks already on the wafer and are
  written with `COMBINE_ZERO_FIRST "N"`.
- The marks can also be your own mark images exposed on the first layer, with no generated PM
  at all. The example job does this: its 0 degree job exposes the lens and its mark images
  together on layer 1.

**Marks.** Each mark has an ID, a position on the wafer (mm), and an image:

- **PM (generated)**: the stepper's standard primary alignment mark (0.41 mm), exposed from the
  PM reticle (Cell tab) on layer 0. The stepper knows these marks are where layer 0 put them.
- **One of your images**: a mark from your own reticle. You expose it yourself with a placement
  on some layer, and the stepper takes your word for where it is. Check such marks with
  **Correlate Marks** (section 11).

**Strategies.** A **Strategy ID**, the marks it uses (Ctrl+click for several), and
**Required marks**, how many the stepper must find. Four marks spread around the wafer is
usual.

**Bindings.** Which layer aligns with which strategy, and the usage: **A** (active) or **N**
(none).

## 9. Process tab: exposures and leveling

Pick a layer at the top.

**Exposures.** Add the images this layer exposes, each with a **dose** (mJ/cm²) and **focus**
(µm). An image is exposed at every point of its pattern. The same image can be exposed on
several layers at different doses. **Copy** duplicates an exposure.

**Leveling Methods.** Level Z, RX, RY for the layer: **D** default, **G** global, **L** local,
**N** none.

## 10. Graphics window

**Show Graphics** opens it; it follows your edits.

- **Wafer Layout**: the wafer, every exposed field with its mask geometry (or a labelled box
  while the GDS loads or when it is too dense to draw), alignment marks as crosses. Rotated
  layers are drawn turned about the wafer centre, as the stepper exposes them.
- **Mask Layout**: pick a mask; it shows the mask geometry with each image's rectangle.

Zoom: drag **down** to zoom into a box, drag **up** to zoom out, **Home** resets. The cursor
position is shown in µm.

The main window's **Image** tab switches the graphics to Mask Layout, any other tab to Wafer
Layout.

## 11. Generating: jobs, GDS, mark correlation

The buttons are at the bottom right of the main window. Save the job first: its file name is
the base name of everything written, in the same folder.

**Generate Job** checks the dies rule (section 4), then writes the stepper job:

- one layer angle: `<name>.txt`
- several angles: `<name>_<angle>deg.txt` per angle, for example `lens_0.0deg.txt`,
  `lens_15.0deg.txt`
- when a rotated layer aligns: also `<name>_marks.txt` (section 12)

**Generate GDS** writes `<name>.gds`. Its top cell holds one cell per exposed layer
(GDS layers 0, 1, 2, ... in order), plus:

| GDS layer | Content |
|---|---|
| 100 | Each field's outline, with a 0.25 mm margin per side |
| 900 | The wafer outline |
| 901 | The PM alignment-mark geometry at each mark |
| 902 | A cross at each mark location |

With rotated aligned layers it also holds a `stepper@<angle>` cell per angle: the wafer as the
alignment sensor sees it after the prealigner turn. A correctly pre-rotated mark appears
straight in that view.

**Correlate Marks** checks, for every mark every aligned layer uses, that the stepper will find
it: the mark exposed on the wafer is turned as the prealigner turns the wafer and correlated
against the PM template. It writes `<name>_correlation.png` (one panel per mark: template in
blue, the mark as it arrives in red, after the fit in green) and lists one line per mark:

    [PASS] mark    1 @  15.0deg  dx= +0.0nm dy= +0.0nm dtheta= +0.000deg  score=1.000  [exposed:M15]

- **dx, dy**: the mark's placement error as the sensor sees it.
- **dtheta**: its leftover rotation. A mark that was not pre-rotated shows the layer's rotation
  here and fails.
- **score**: correlation with the PM template, 0 to 1.
- **source**: `exposed:<image>` (a mark you exposed was found there), `PM@nominal` (a
  generated PM mark, checked for a layer at the angle the marks were put down at), or a reason
  it failed, such as `no exposed mark @ (x, y)`.

The PM template is always horizontal, as the sensor's is. Each mark is turned by the angle it
was exposed at and then back by the prealigner turn of the layer that looks for it, so only the
difference between the two angles matters.

A mark passes when dx and dy are within 5 µm, dtheta within 0.5 degrees and the score at least
0.4. A pre-rotated mark may show dtheta of -0.02 degrees: that is pixel rounding in the
correlation (README: Known issues), not a real error.

## 12. Rotated layers

A PAS5500 job has one wafer rotation, so layers at different angles go into separate jobs, one
per angle, run one after another on the same wafer.

The prealigner turns the wafer by **minus** the layer's rotation. A layer at +15 degrees puts
its pattern at +15 degrees on the wafer. This was checked on the PAS5500.

An aligned layer looks for its marks after the wafer has turned, and a mark exposed at angle
a arrives at the sensor of a layer at angle b turned by a - b. The generated PM marks are put
down with layer 0, at the first layer's angle, so a layer at that angle finds them straight.
For a layer at any other angle:

- Marks must be where the turn brings them under the sensor. The generator works this out
  from each mark's position; you give mark positions in wafer coordinates as usual.
- The marks must be **pre-rotated**: drawn on the reticle turned so that, after the prealigner
  turn, they lie straight. The example's `m15`, `m30`, ... images are such marks. A mark turned
  more than a degree or so from straight is not found.
- When a rotated layer aligns, the generator also writes `<name>_marks.txt`: an unaligned job
  that exposes all the marks first. (This marks job is still a scaffold: it steps the marks as
  plain placements. Check it before use, or expose the marks another way, such as with layer 0
  combined into the 0 degree job as the example does.)

Run **Correlate Marks** before you go to the tool: it catches marks that are not pre-rotated,
or that are not where the turned layer looks for them.

A sequence that has worked on the PAS5500 with a chemically amplified resist (UV210): expose
the 0 degree job (with layer 0 combined, so the marks are printed), post-exposure bake, then run
the rotated jobs aligning to the baked latent image of the marks, without developing in
between.

## 13. On the stepper

1. Copy the `.txt` job files to the stepper's workstation.
2. Compile each one. The repo's `solaris/` folder has **asmlimport**, which does this from any
   folder (see the next section); or run `pas_recipe_import` yourself:

   ```
   pas_recipe_import <job text file> <job name>
   ```

   On the PAS5500 we use, it takes bare file names: run it from the home folder, with the text in
   `~/user_data`; the compiled job appears in `~/user_data/jobs`. Errors are appended to
   `~/ER/ER_event_log`. Copy the compiled job to wherever the stepper reads jobs (on ours,
   `/scratch`).
3. In **Batch Control**, load the job. Each image shows the job's reticle ID as its *Search ID*
   (for example `CNF*`); choose the actual reticle there. Its ID must match the Search ID, so a
   plate the pattern does not cover cannot be chosen: fix the bar code and regenerate. Energy,
   focus, NA and sigma can be changed per image before the run.
4. Check in Batch Control that the images listed are the job's own. We have seen a batch list
   images that were not in the job.

### Compiling with asmlimport

`pas_recipe_import` takes bare file names, reads the text from `~/user_data` and writes the job
into `~/user_data/jobs`, and reports errors only in the ER log. `asmlimport` hides all of that:
give it job texts from any folder and it compiles each one, puts the job beside its text (or in
a folder you name), and prints one line per job, OK, SKIPPED or FAILED, with the importer's
output and ER log lines for a failure. Nothing of yours in `~/user_data` is touched.

It runs on the workstation as it is: a Bourne shell script, and a window written for its
Java 1.3.1.

**Build the bundle** (on a PC with JDK 8, the last that compiles for Java 1.3):

```
solaris/build.sh            # JDK8=/path/to/jdk1.8 if it is not in the default place
```

It writes `solaris/dist/asml-solaris.tar`. Copy that to the workstation and unpack it in your home
folder (`cd ~; tar xf asml-solaris.tar`), which makes `~/asml-solaris`.

**The command** (paths relative to where you are):

```
~/asml-solaris/asmlimport myjob.txt                 the job goes beside the text
~/asml-solaris/asmlimport myjob_*deg.txt            a whole rotated set
~/asml-solaris/asmlimport -s myjob.txt              and a copy in /scratch
~/asml-solaris/asmlimport -o /scratch myjob.txt     into /scratch only
~/asml-solaris/asmlimport -n other myjob.txt        name the compiled job "other"
~/asml-solaris/asmlimport -f myjob.txt              replace a compiled job already there
~/asml-solaris/asmlimport -v myjob.txt              show the importer's output for every job
~/asml-solaris/asmlimport -e 40                     the last 40 lines of the ER log
```

**The window**: `~/asml-solaris/asmlimport-gui &`. Pick the job texts folder (left list) and
the folder for compiled jobs (right list); both default to `/scratch`. Select texts and
**Compile selected**. With one text selected, **Job name** renames the compiled job.

`solaris/README.txt` has the details.

## 14. Writing a job as a script

`asml18.py` can be used without the GUI. Run it on its own (`python asml18.py`) and its `main()`
writes the example below, using `ASMLens.gds` from the repo, as `example_script.txt` and
`example_script.gds` beside it. In outline:

```python
from asml18 import (Point, Distrib, Mask, Image, Expo, Layer, Illume, Alignment, Mark,
                    Wafer, read_gds)
import gdstk

lib  = read_gds("mymask.gds")                    # read in µm
cell = gdstk.Cell("mask")
for p in lib["top"].get_polygons():
    if p.layer == 1:                             # the layers the reticle was made from
        cell.add(p)
mask = Mask("M1", "CNF*", cell)                  # id, bar code (search pattern), geometry

die = Image("DIE", mask, Point(10.0, 10.0), Point(-6.0, 6.0))   # size, shift (mm)
die.set_pattern(Distrib([Point(x, y) for x in (-10, 0, 10) for y in (-10, 0, 10)]))
pads = Image("PADS", mask, Point(5.0, 5.0), Point(6.0, -6.0))
pads.set_pattern(Distrib([Point(10.0, 10.0)]))

align  = Alignment.default4()                    # four generated PM marks at +-40 mm
layer1 = Layer("1", Expo(die, 25.0, 0.0), illume=Illume(Illume.DEFAULT))      # unaligned
layer2 = Layer("2", Expo(pads, 30.0, 0.1), align, Illume(Illume.DEFAULT))     # aligned

w = Wafer()                                      # 4 inch
w.set_cell(cell_x=22.0, cell_y=22.0, edge_exclusion=1.0,
           number_dies=(1, 1), min_dies=0)
w.add(layer1)
w.add(layer2)
lib = w.write_file("myjob")      # myjob.txt: layer 0 (the PM marks), layer 1, layer 2
lib.write_gds("myjob.gds")       # the preview
```

| Class | What |
|---|---|
| `Point(x, y)` | A point or size, mm |
| `Mask(id, bar_code, cell)` | A reticle: its gdstk cell at wafer scale in µm |
| `Image(id, mask, size, shift, origin=None)` | A field on a mask; `origin` defaults to `shift` |
| `Distrib(points)` | A pattern; give it to an image with `image.set_pattern(...)` |
| `Expo(image, dose, focus)` | One exposure |
| `Illume(type, na, sigin, sigout)` | `Illume.DEFAULT`, `CONVENTIONAL`, `ANNULAR`, `QUADRUPOLE` |
| `Mark(id, image, Point)`, `Mark.pm_mark(id, x, y)` | An alignment mark; `pm_mark` uses the generated PM |
| `Alignment(name, marks, required)`, `Alignment.default4()` | A strategy |
| `Layer(id, expo, alignment, illume, rotation=0.0)` | A layer; `add_expo(...)` for more; `strategy_usage`, `level_z`, `level_rx`, `level_ry` attributes |
| `Wafer(w=FOUR_INCH)` | The job: `add(layer)`, `set_cell(...)`, `pm_reticle`, `set_zero_one_combined()`, `write_file(name, write_job=True)`, `correlate_marks(plot_path=...)` |

`write_file` writes the job text into the current folder and returns the preview as a gdstk
library.

## 15. The .asmlj file

Plain JSON, saved by File > Save. Its top-level keys:

| Key | Holds |
|---|---|
| `cell` | Cell tab settings, `combine_zero_first`, `pm_reticle` |
| `masks` | id, bar_code, gds_file (relative to the .asmlj when beside or below it), cell_name, sel_layers, window |
| `images` | id, mask_id, size_x/y, shift_x/y, origin_x/y |
| `layers` | id, rotation, na, sigma_in, sigma_out, illume |
| `marks` | id, image_id (`PM (generated)` or an image id), x, y |
| `alignments` | name, required, mark_ids |
| `exposures` | layer_id, image_id, dose, focus |
| `layer_process` | per layer id: strategy_id, strategy_usage, level_z/rx/ry |
| `patterns` | per image id: the placement points |
| `pattern_mode`, `pattern_grid`, `pattern_code`, `pattern_csv_file`, `pattern_step` | how each image's points were made, so the Pattern tab can show it again |

You can write or edit `.asmlj` files with other tools; `patterns` is what the generator uses.

## 16. Troubleshooting

| Symptom | Cause, fix |
|---|---|
| "too large to flatten as a mask" | The mask cell repeats shapes millions of times. Pick a sub-cell, or set Limit to Area on the mask |
| Placement dialog at Generate | Placements fail the dies rule (section 4): Move Placements, Adjust Limit, or change the cell settings |
| Wafer view shows labelled boxes, not geometry | The GDS is still loading, or too dense to draw: the job is unaffected |
| Batch Control: sigma inner/outer range error | Explicit NA or sigma outside the tool's limits: use Default, or values inside the table in section 7 |
| An aligned rotated job asks for the COMBI reticle | It was made by a version before 2026-12-01, which combined layer 0 in every rotation: regenerate it |
| Correlate Marks: `no exposed mark @ (x, y)` | A rotated layer aligns to a mark, but nothing is exposed where the prealigner turn brings that mark: the mark is missing, or at the wrong position |
| Correlate Marks: FAIL with dtheta near the layer's rotation | The mark is not pre-rotated |
| GUI will not start on Windows | Use a python.org Python in a virtual environment (README) |
