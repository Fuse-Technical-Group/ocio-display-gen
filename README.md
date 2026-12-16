# ocio-display-gen

ocio-display-gen turns measurements of an LED display into an
[OpenColorIO](https://opencolorio.org) (OCIO) config. The renderer then
maps content to what the LED display can really show, so the correction
happens where it can be inspected, instead of inside a processor whose
math is unknown.

An LED display rarely matches a broadcast standard. Its primaries, white
point, peak luminance, and response are whatever the panels and their
processor produce. ocio-display-gen reads those as measured, registers the
LED display as an OCIO display in a prebuilt ACES config, and offers a
choice of views for how content reaches it. Alongside the config, it writes the values the
LED display should emit for a set of test patches, so a second measurement
can confirm that it shows what the config predicts.

The output extends a full ACES studio config rather than shipping the LED
display on its own. Many programs that read OCIO, including Disguise media
servers, load exactly one config and cannot merge two at run time. The
LED display therefore has to live beside every color space the show
already uses.

## Installation

ocio-display-gen needs Python 3.11 or later and
[uv](https://docs.astral.sh/uv/). From a clone of the repository, install
the dependencies:

```sh
uv sync
```

## Usage

Generate a config from the show manifest in the working directory:

```sh
uv run ocio-display-gen
```

The repository ships a manifest and a measured LED display, so the command
produces a config without any setup. It writes three things beside the
manifest:

- `custom_display_config.ocio`, the config.
- `custom_display_config.predictions.yaml`, the light each test patch
  should produce.
- `custom_display_config.probe/`, two images for each test patch.

To read a different manifest or write somewhere else, pass `--manifest`
or `--output-dir`.

To use the config, point a program that reads OCIO at it, then choose the
OCIO display named for the LED display, and one of its views:

```sh
export OCIO=/path/to/custom_display_config.ocio
```

In PowerShell, set `$env:OCIO` instead.

### Views

A view is a rendering intent. The OCIO display for the LED display
carries three, and an operator switches between them in the program
without generating the config again.

| View | Use it for |
| --- | --- |
| VP Radiometric (default) | An LED display photographed as a light source. Scene-linear values become absolute light, and only colors past the LED display's gamut are compressed. |
| ACES 2.0 | An LED display showing finished pictures, such as image magnification or brand content. The ACES 2.0 output transform tone-maps to the LED display's measured peak and primaries. |
| Colorimetric | Measurement and verification. No rendering, and a hard clip at the gamut boundary. |

### The show manifest

`show_manifest.yaml` holds the decisions a person makes and reviews.
Every field in the shipped file carries a comment, so it doubles as the
reference:

- The names of the panel and processor, which compose the display's name.
- The signal contract the processor is locked to: its transfer function,
  intensity, and processing features.
- The base ACES config, chosen by `ocio://` URI. The shipped manifest
  selects the ACES 2.0 studio config for OCIO 2.5. For a program built on an
  older OCIO, the file's comment gives the ACES 1.3 values.
- How content white maps to the LED display's white, and where highlights stop.
- The scene-linear brightness of VP Radiometric, and how it treats light
  brighter than the LED display's peak.
- A pointer to the measurements to use.

### Accepting measurements

A measurements file is written by the instrument session that took the
measurements, and nobody edits it. The manifest points at one by path and
by its SHA-256 hash. Recording that hash is the act of accepting the
measurements, and generation refuses to run if the file on disk no longer
matches it:

```sh
shasum -a 256 measurements/<file>.yaml
```

## Verifying the LED display

Each test patch has two images in the probe directory. The PNG holds the
exact code values the config should send to the LED display. The EXR holds the
scene-linear content that produces those code values, in the config's
scene reference space, for testing the show's own renderer. Tag an EXR as
that space when you play it.

Show each patch on the LED display, measure it, and compare the reading with the
predictions file. Judging the differences belongs to
[OLE-Toolset](https://github.com/OpenLEDEval/OLE-Toolset).

A predictions file can sit on a show machine long after it was written.
To confirm that it still describes the config beside it, check it:

```sh
uv run ocio-display-gen --check-predictions custom_display_config.predictions.yaml
```

The command exits non-zero when the config's bytes have changed since the
predictions were written.

## Development

Run the tests with `uv run pytest`. The design is recorded in
[REQUIREMENTS.md](REQUIREMENTS.md), [SPEC.md](SPEC.md), and
[ROADMAP.md](ROADMAP.md).

## License

BSD 3-Clause. See [LICENSE](LICENSE).
