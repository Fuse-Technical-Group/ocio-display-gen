# ocio-display-gen

ocio-display-gen moves a display's color management out of the display
and into [OpenColorIO](https://opencolorio.org) (OCIO). It reads
measurements of a display whose primaries match no broadcast standard,
and writes an OCIO config that maps content to what that display can
really show. The correction then happens in the renderer, where anyone
can inspect it, instead of inside a processor whose math is unknown.

Any display works, provided it can run in native mode. In native mode,
the display shows the code values it receives on its own primaries,
without converting them to a standard color space first. The config
takes over that conversion, so the measurement has to describe the
panel itself and not a correction stacked on top of it. A correction
that treats every frame the same, such as a processor's low-level
linearity fix, counts as part of the display and is measured with it.
Features that adapt to the picture from frame to frame have to be off,
because with them on, one code value no longer produces one light
level. The show manifest declares which features are on, and the
generator records that state in the config.

An LED display is the usual example. Its primaries, white point, peak
luminance, and response are whatever the panels and their processor
produce. An LCD that can bypass its own color processing works the same
way.

ocio-display-gen reads those values as measured and adds the display to
a prebuilt ACES config as an OCIO display: the named output that a
program lists when you choose where content goes. The OCIO display
offers a choice of views for how content reaches the screen. Alongside
the config, the generator writes the values the display should emit for
a set of test patches, so a second measurement can confirm that it
shows what the config predicts.

The output extends a full ACES studio config rather than shipping the
display on its own. Many programs that read OCIO, including Disguise
media servers, load exactly one config and cannot merge two at run
time. The display therefore has to live beside every color space the
show already uses.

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

The repository ships a manifest and measurements of an LED display, so
the command produces a config without any setup. It writes three things beside the
manifest:

- `custom_display_config.ocio`, the config.
- `custom_display_config.predictions.yaml`, the light each test patch
  should produce.
- `custom_display_config.probe/`, two images for each test patch.

To read a different manifest or write somewhere else, pass `--manifest`
or `--output-dir`.

To use the config, point a program that reads OCIO at it, then choose the
OCIO display named for your display, and one of its views:

```sh
export OCIO=/path/to/custom_display_config.ocio
```

In PowerShell, set `$env:OCIO` instead.

### Views

A view is a rendering intent. The generated OCIO display carries three,
and an operator switches between them in the program without generating
the config again.

| View | Use it for |
| --- | --- |
| VP Radiometric (default) | A display photographed as a light source, such as an LED display in virtual production. Scene-linear values become absolute light, and only colors past the display's gamut are compressed. |
| ACES 2.0 | A display showing finished pictures, such as image magnification or brand content. The ACES 2.0 output transform tone-maps to the display's measured peak and primaries. |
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
- How content white maps to the display's white, and where highlights stop.
- The scene-linear brightness of VP Radiometric, and how it treats light
  brighter than the display's peak.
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

## Verifying the display

Each test patch has two images in the probe directory. The PNG holds the
exact code values the config should send to the display. The EXR holds
the scene-linear content that produces those code values, in the config's
scene reference space, for testing the show's own renderer. Tag an EXR as
that space when you play it.

Show each patch on the display, measure it, and compare the reading with
the predictions file. Judging the differences belongs to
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
