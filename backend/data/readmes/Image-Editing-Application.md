---
project_name: Image-Editing-Application
description: 'Graphical Image Manipulation and Enhancement Application'
language: Java
last_updated: 2026-05-23T01:52:05Z
repo_url: https://github.com/KsheerajP/Image-Editing-Application
---

# GRIME: Graphical Image Manipulation and Enhancement Application

A fully featured Java image editor supporting 20+ operations via a **Swing GUI**, **Terminal mode** and **Script mode**,  built from scratch using MVC architecture, the Command pattern and custom pixel-level transformation logic.


## Table of Contents

- [Overview](#overview)
- [Three Ways to Run](#three-ways-to-run)
- [Architecture](#architecture)
- [How the Code is Structured](#how-the-code-is-structured)
- [Model Layer — How Images Work Internally](#model-layer--how-images-work-internally)
- [Transformation Deep Dive](#transformation-deep-dive)
- [Controller Layer — How Commands Work](#controller-layer--how-commands-work)
- [View Layer — GUI and Terminal](#view-layer--gui-and-terminal)
- [Design Patterns Used](#design-patterns-used)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Supported File Formats](#supported-file-formats)
- [Test Coverage](#test-coverage)
- [Key Technical Details](#key-technical-details)
- [Known Gaps and Limitations](#known-gaps-and-limitations)
- [Image Credits](#image-credits)

**For all commands, script syntax, GUI controls, and usage examples, see [USEME.md](USEME.md).**


## Overview

GRIME is a Java-based image editing application that lets users load images, apply a wide range of transformations, preview results in real time, and save output in multiple formats. It was built without any external image processing libraries with every transformation from blur to Haar wavelet compression is implemented from scratch at the pixel level.

The application supports three interaction modes:
- A **Swing-based GUI** with live histogram display and split-preview
- A **Terminal (text) mode** for interactive command entry
- A **Script mode** for batch processing via a command file


## Three Ways to Run

```bash
# GUI mode (default — no args)
java -jar res/GRIME.jar

# Terminal mode
java -jar res/GRIME.jar -text

# Script mode
java -jar res/GRIME.jar -file res/script.txt
```

Requires **Java 11 or newer**. No external dependencies.


## Architecture

```
Main.java
    │
    ├── args = none    →  SwingController ──────────────→ ImageEditorJFrame (Swing GUI)
    │                         │ extends                          │
    ├── args = -text   →  SimpleController ──────────→  TerminalView
    │                         │ reads from
    └── args = -file   →  SimpleController ──────────→  FileReader (script.txt)
                              │
                              ↓
                         HashMap<String, ControllerCommand>
                              │  (one entry per operation)
                              ↓
                         ImageManagerModel
                              │  (stores images as name → PixelImage map)
                              ↓
                         PixelImage.applyFilter(ImageTransformation)
                              │
                              ↓
                         Pixel[][] (result stored back into model)
```

The `SwingController` **extends** `SimpleController`, which translates GUI events (button clicks, spinner changes) into the same text command strings that `SimpleController` already knows how to execute. This means all transformation logic lives in one place.


## How the Code is Structured

```
src/
├── Main.java                                  Entry point — mode selection
├── model/
│   ├── Image.java                             Interface: getPixel, getHeight, getWidth, applyFilter, clamp
│   ├── PixelImage.java                        Implementation: 2D Pixel[][] grid
│   ├── Pixel.java                             Interface: getR, getG, getB, getA
│   ├── RGBAPixel.java                         Implementation: stores 4 int channels (r, g, b, a)
│   ├── ImageModel.java                        Interface: import, export, applyTransformation, etc.
│   ├── ImageManagerModel.java                 Implementation: HashMap<String, Image> image store
│   └── transformations/
│       ├── ImageTransformation.java           Interface: Pixel[][] apply(Image)
│       ├── ColorTransformation.java           Enum: matrix-based transforms (sepia, luma, RGB components)
│       ├── KernelTransformation.java          Abstract: convolution kernel logic
│       ├── BlurTransformation.java            Extends Kernel: 3×3 Gaussian blur kernel
│       ├── SharpenTransformation.java         Extends Kernel: 5×5 sharpen kernel
│       ├── BrightenTransformation.java        Adds flat increment to every channel
│       ├── HorizontalFlipTransformation.java  Mirrors pixels left-right
│       ├── VerticalFlipTransformation.java    Mirrors pixels top-bottom
│       ├── CompressionTransformation.java     Haar wavelet transform + thresholding + inverse
│       ├── ColorCorrectionTransformation.java Histogram peak alignment per channel
│       ├── LevelsAdjustmentTransformation.java Quadratic curve: maps b/m/w points
│       ├── HistogramGenerator.java            Builds 256×256 RGB line chart as a PixelImage
│       ├── DownscaleTransformation.java       Bilinear interpolation resize
│       ├── ValueTransformation.java           Sets each pixel to max(R, G, B)
│       └── multiimage/
│           ├── MultiImageOperation.java       Interface: Pixel[][] apply(Image[])
│           └── RGBCombineOperation.java       Combines R channel of img1, G of img2, B of img3
├── controller/
│   ├── ImageEditorController.java             Interface: run()
│   ├── SimpleController.java                  Reads text commands, dispatches to command map
│   ├── SwingController.java                   Extends Simple — translates GUI events to commands
│   └── commands/
│       ├── ControllerCommand.java             Interface: execute(ImageModel, String[])
│       ├── ColorCommands.java                 Enum: wraps all ColorTransformation variants
│       ├── BlurCommand.java                   Handles blur / blur split / blur mask
│       ├── SharpenCommand.java
│       ├── BrightenCommand.java
│       ├── HorizontalFlipCommand.java
│       ├── VerticalFlipCommand.java
│       ├── LoadCommand.java                   Detects extension, routes to PPM or ImageIO
│       ├── SaveCommand.java
│       ├── RGBSplitCommand.java
│       ├── RGBCombineCommand.java
│       ├── CompressionCommand.java
│       ├── ColorCorrectCommand.java
│       ├── LevelsAdjustCommand.java
│       ├── HistogramCommand.java
│       ├── DownscaleCommand.java
│       └── ValueComponentCommand.java
├── view/
│   ├── ImageEditorView.java                   Interface: writeMessage(String)
│   ├── TerminalView.java                      Prints to System.out
│   ├── ImageEditorSwingView.java              Interface: showImage, showHistogram, openFile, etc.
│   └── ImageEditorJFrame.java                 Full Swing GUI — JFrame, JMenuBar, JScrollPane, JSpinner
test/                                          Full test suite — one file per class
res/
├── GRIME.jar                                  Compiled runnable JAR
├── script.txt                                 Sample batch script
├── test.jpg / tinytest.png / tinytest.ppm     Test images
├── *mask*.png / *mask*.jpg                    Mask images for masking tests
├── test-compressed-*.jpg                      Sample compression outputs
├── test-histogram*.jpg                        Sample histogram outputs
└── class diagram.png                          UML class diagram
```


## Model Layer — How Images Work Internally

### `RGBAPixel` — The Atom of the System
Every image is made up of `RGBAPixel` objects. Each stores four `int` channels: R, G, B, A. The constructor clamps negatives to 0 automatically. Alpha defaults to 255 (fully opaque) when not specified.

```java
new RGBAPixel(255, 128, 0)      // orange, fully opaque
new RGBAPixel(255, 128, 0, 200) // orange, semi-transparent
new RGBAPixel(otherPixel)       // copy constructor
```

### `PixelImage` — The Grid
Images are stored as a 2D `Pixel[][]` grid with a `maxValue` (255 for standard images, up to 65535 for PPM). Key behaviors:
- `getPixel(i, j)` returns a **black pixel** for out-of-bounds indices, this is intentional and used by the kernel convolution to handle image edges cleanly.
- `clamp(double val)` keeps values within `[0, maxValue]`, used everywhere after math operations to prevent overflow.
- `applyFilter(transformation)` returns a **new** `PixelImage`, where images are immutable; every transformation produces a new image rather than mutating the source.

### `ImageManagerModel` — The Image Store
All named images live in a `HashMap<String, Image>`. The model provides four `apply` variants:

| Method | What it does |
|--------|-------------|
| `applyTransformation` | Apply to full image |
| `applyTransformationWithSplit` | Apply to left X% only, keep original on right |
| `applyTransformationWithMask` | Apply only where mask pixel is black (R=G=B=0) |
| `applyMultiImageOperation` | Combine multiple named images (RGB combine) |

It also handles all file I/O:
- **PPM** — custom parser, reads P3 format manually via `Scanner`, validates header and channel values
- **JPEG / PNG** — via Java's `ImageIO`, reads ARGB values using bit-shifting
- **Export** — `exportImageRGB` and `exportImageARGB` produce `BufferedImage` for display or file save


## Transformation Deep Dive

### Matrix-Based Color Transforms (`ColorTransformation` enum)
All single-pixel color operations use a 3×3 matrix multiplication. Each enum constant defines its own matrix:

| Transform | Matrix Effect |
|-----------|--------------|
| `RedComponentTransformation` | `[1,0,0]` per row — sets G and B to the R value |
| `GreenComponentTransformation` | `[0,1,0]` per row |
| `BlueComponentTransformation` | `[0,0,1]` per row |
| `LumaTransformation` | `[0.2126, 0.7152, 0.0722]` — weighted grayscale (human perception) |
| `IntensityTransformation` | `[1/3, 1/3, 1/3]` — simple average |
| `SepiaTransformation` | Standard sepia matrix (warm brownish tone) |

Being an enum means these are singletons with no instantiation cost and the `ColorCommands` controller enum maps directly to them.

### Kernel Convolution (`KernelTransformation` abstract class)
Blur and Sharpen use convolution for each pixel, the surrounding neighborhood is multiplied element-wise with the kernel and summed. The abstract class enforces that kernels must be **square** and **odd-dimensioned** (so there is always a center pixel).

- **Blur** — 3×3 Gaussian kernel. Center weight `1/4`, edges `1/8`, corners `1/16`. Sums to 1.0 so brightness is preserved.
- **Sharpen** — 5×5 kernel with negative outer weights and a large center positive. Amplifies high-frequency detail.

Out-of-bounds neighbor lookups return black pixels (from `PixelImage.getPixel`), which naturally darkens image borders after filtering.

### Haar Wavelet Compression (`CompressionTransformation`)
The most algorithmically complex transformation. Pipeline per channel (R, G, B):

```
1. Pad image to nearest power-of-2 dimensions
2. Apply 2D Haar wavelet transform (rows then columns, halving each pass)
3. Threshold: sort absolute values, zero out the bottom compressionRatio% 
4. Apply inverse 2D Haar wavelet transform
5. Clamp results back to [0, 255]
```

The `transform()` step computes averages `(a+b)/√2` and differences `(a-b)/√2` for pairs, separating coarse structure (averages) from fine detail (differences). Zeroing out the small differences is what causes lossy quality loss at high compression percentages.

A compression of `0%` produces an identical image (used internally by `SwingController` to copy images efficiently).


### Levels Adjustment (`LevelsAdjustmentTransformation`)
Fits a **quadratic curve** `f(x) = ax² + bx + c` through three control points: black point (maps to 0), midtone (maps to 128), white point (maps to 255). The coefficients `a`, `b`, `c` are solved algebraically in the constructor, then applied per pixel per channel. Validates that `b < m < w` and all values are in `[0, 255]`.


### Color Correction (`ColorCorrectionTransformation`)
1. Compute the R, G, B histograms across all pixels
2. Find the peak frequency position for each channel (ignoring values < 10 and > 245 to avoid being skewed by pure blacks/whites)
3. Compute the average of the three peaks
4. Shift each channel's values by `(avgPeak - channelPeak)` to align all peaks

This corrects color cast if the image has a blue tint, it shifts the B channel left and R/G channels right.


### Histogram Generator (`HistogramGenerator`)
Produces a **256×256 pixel image** of the R, G, B distributions as overlaid line charts:
- Counts frequency of each value (0–255) per channel
- Normalizes by the max frequency
- Draws lines column by column, connecting previous to current height
- Colors are additive: red channel draws `(255, 0, 0)`, green draws `(0, 255, 0)`, blue draws `(0, 0, 255)`. Where two channels overlap their colors add — R+G = yellow, R+B = magenta, G+B = cyan, all three = white.


### Downscale (`DownscaleTransformation`)
Uses **bilinear interpolation** which maps each output pixel to a floating-point position in the source image, then blends the four surrounding source pixels (top-left, top-right, bottom-left, bottom-right) weighted by fractional distance. This produces smoother results than nearest-neighbor. A small epsilon offset (`0.000000001`) ensures `Math.ceil` returns the correct next integer for exact-integer coordinates.


### RGB Combine (`RGBCombineOperation`)
Takes exactly 3 images, first takes the R channel from image 1, G channel from image 2, B channel from image 3. Validates all three have matching dimensions. Used with `rgb-split` to enable selective per-channel editing workflows.

## Controller Layer — How Commands Work

### `SimpleController`
On construction, builds a `HashMap<String, ControllerCommand>` mapping every command keyword (`"blur"`, `"load"`, `"sepia"`, etc.) to its handler. On `run()`:

1. Reads input line by line
2. Strips inline comments (everything after `#`)
3. Parses tokens respecting quoted paths (regex handles `"path with spaces"`)
4. Looks up the command in the map, calls `execute(model, args[])`
5. `"run"` is special-cased — recursively loads and runs a script file by temporarily swapping `this.input`

Unknown commands print `"Unrecognized command"` via the view. Invalid args throw `IllegalArgumentException` which the controller catches and displays.

### `SwingController`
Extends `SimpleController` and implements `ActionListener` and `ChangeListener`. Translates GUI events into text commands:

- A menu item click fires an `ActionEvent` — `actionPerformed()` builds a command string like `"blur current preview split 50"` and feeds it to `super.run()` via a `StringReader`
- The split spinner fires `ChangeEvent` — `stateChanged()` re-fires the last action with the updated split percentage, producing a live preview update
- Preview mode is tracked as a boolean flag — when on, operations target a `"preview"` image instead of `"current"`, and the original is never modified
- After every action, `showCurrentImage()` re-renders the image and regenerates the histogram


## View Layer — GUI and Terminal

### `TerminalView`
One method: `writeMessage(String)` → `System.out.println`. That's it.

### `ImageEditorJFrame`
Built entirely with `javax.swing`. Layout breakdown:

```
JFrame (1000×500)
└── JScrollPane
    └── JPanel (BorderLayout)
        ├── JMenuBar
        │   ├── File Menu  → Open, Save
        │   └── Operation Menu → all 13 transformations (alphabetical, via TreeMap)
        └── imagesPanel
            ├── JScrollPane (640×360) → imageLabel (current image)
            └── sidePanel
                ├── previewTogglePanel
                │   ├── JCheckBox "Preview Mode"
                │   ├── JLabel "Split percentage:"
                │   └── JSpinner (0–100, default 50)
                └── histogramPanel (256×256) → histogramLabel
```

Menu items are constructed dynamically from the `Map<String, String>` passed in by `SwingController`, labels are the display names and values are the action command strings. This keeps the view completely decoupled from operation logic.

File dialogs use `JFileChooser`. Input dialogs (for compression %, levels, downscale dimensions) use `JOptionPane.showInputDialog`. Errors are shown via `JOptionPane.showMessageDialog`.


## Design Patterns Used

| Pattern | Where | How |
|---------|-------|-----|
| **MVC** | Whole app | Model (`model/`), View (`view/`), Controller (`controller/`) are fully separated |
| **Command** | `controller/commands/` | Each operation is its own `ControllerCommand` class with `execute(model, args[])` |
| **Strategy** | `ImageTransformation` | Any transformation can be passed to `applyFilter()` — model doesn't know which |
| **Enum as Singleton** | `ColorTransformation`, `ColorCommands` | Stateless transforms defined once, reused everywhere |
| **Template Method** | `KernelTransformation` | Abstract class defines the convolution loop; subclasses only supply the kernel matrix |
| **Inheritance** | `SwingController extends SimpleController` | GUI controller reuses all text command logic without duplication |


## Quick Start

### Prerequisites
- Java 11 or newer
- No external libraries required

### Run the JAR

```bash
# GUI
java -jar res/GRIME.jar

# Terminal
java -jar res/GRIME.jar -text

# Script
java -jar res/GRIME.jar -file res/script.txt
```

### Compile from Source

```bash
javac -d out src/**/*.java src/*.java
java -cp out Main
```

### Sample Script (`res/script.txt`)
```
load res/test.jpg test
blur test testblur
sepia testblur testsepia
save res/output.jpg testsepia
```

For the full list of commands, syntax, examples, GUI controls, and split/mask usage, see **[USEME.md](USEME.md)**.



## Supported File Formats

| Format | Load | Save | Notes |
|--------|------|------|-------|
| JPEG / JPG | ✅ | ✅ | Via Java `ImageIO` |
| PNG | ✅ | ✅ | Via Java `ImageIO`, supports alpha |
| PPM (P3) | ✅ | ✅ | Custom parser, plain-text ASCII format |


## Test Coverage

The test suite covers every layer independently with each command, transformation, model class, and view has its own test file:

| Area | Test Files |
|------|-----------|
| Model (Image, Pixel, Manager) | `PixelImageTest`, `RGBAPixelTest`, `ImageManagerModelTest` |
| All transformations | One file per transformation class (~18 files) |
| All controller commands | One file per command class (~20 files) |
| Controllers | `SimpleControllerTest`, `SwingControllerTest` |
| Views | `TerminalViewTest`, `ImageEditorJFrameTest` |


## Key Technical Details

| Detail | Value |
|--------|-------|
| Language | Java |
| Java version | 11+ |
| External libraries | None — all image processing from scratch |
| Image representation | `Pixel[][]` 2D grid + `maxValue` |
| Pixel storage | 4 `int` channels (R, G, B, A) |
| Out-of-bounds pixel access | Returns black pixel — used for clean kernel edge handling |
| Image immutability | Every transformation returns a new `PixelImage` |
| Blur kernel | 3×3 Gaussian, sums to 1.0 |
| Sharpen kernel | 5×5, negative outer ring |
| Compression algorithm | Haar wavelet transform (forward + threshold + inverse) |
| Downscale algorithm | Bilinear interpolation (4-neighbor weighted blend) |
| Levels curve | Quadratic fit through (b→0), (m→128), (w→255) |
| Color correction | Histogram peak alignment, ignores < 10 and > 245 |
| Histogram output | 256×256 px additive RGB line chart |
| Split preview | Pixel-level column splice: transformed left, original right |
| Masking | Applied where mask R=G=B=0 (black pixels) |
| GUI event routing | `ActionEvent` / `ChangeEvent` → text command string → `super.run()` |
| Preview copy mechanism | `compress 0` on current image (0% compression = identical copy) |
| Script comment syntax | `#` character — everything after is ignored |
| Quoted path support | Regex tokenizer handles `"path with spaces"` |


## Known Gaps and Limitations

1. **GUI supports one image at a time** — multi-image workflows (RGB split/combine) require terminal or script mode.
2. **No undo/redo** — there is no history stack; once an operation is applied in GUI mode it cannot be reversed without reloading.
3. **Wake word / Chrome dependency** — N/A (this is a desktop Java app).
4. **Sharpen darkens borders** — out-of-bounds kernel lookups return black pixels, causing edges to darken slightly after sharpening.
5. **Compression on non-power-of-2 images** — the Haar transform pads to the next power of 2. On images with very non-square dimensions this can introduce slight edge artifacts.
6. **No zoom** — the image pane scrolls but does not support zoom in/out.
7. **Stray design note in original README** — a design justification paragraph was accidentally left in the original README from the assignment submission. It has been removed in this version.

---

## Image Credits

- [`res/test.jpg`](res/test.jpg) — Public domain image from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Samoyed-and-teddy-bear.jpg)
- [`res/tinytest.png`](res/tinytest.png) — Created by Supergreennina, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Source: [Wikimedia Commons](https://commons.m.wikimedia.org/wiki/File:Red_Square_(2x2_Pixel).png)

