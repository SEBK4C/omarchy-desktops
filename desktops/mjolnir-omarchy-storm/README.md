# Mjölnir — Omarchy Storm (4K)

[![Mjölnir — Omarchy Storm (4K)](preview.jpg)](mjolnir-omarchy-storm-4k.png)

## Editions

| Edition | Resolution | Wallpaper | Preview | Blender scene | Reframe script |
| --- | --- | --- | --- | --- | --- |
| 16:10 4K | `3840×2400` | [PNG](mjolnir-omarchy-storm-16x10-4k.png) | [`1920×1200` JPG](preview-16x10.jpg) | [`.blend`](mjolnir-omarchy-storm-16x10.blend) | [step 15](scripts/step15_aspect_16x10_4k.py) |
| iPhone | `1320×2868` | [PNG](mjolnir-omarchy-storm-iphone.png) | [`660×1434` JPG](preview-iphone.jpg) | [`.blend`](mjolnir-omarchy-storm-iphone.blend) | [step 16](scripts/step16_aspect_iphone.py) |

In both editions, the rear magenta, coral, and violet lightning forks behind the stone OMARCHY wordmark, strikes the basalt, and disappears beneath the rock at each impact point. The 16:10 edition brings the wordmark to the frame edges and extends the stone extrusion tenfold behind the front bevel. The iPhone edition reserves the top of the composition for the lock screen clock. Both PNGs include embedded metadata and a subtle lower-right attribution.

## Original files

- [`mjolnir-omarchy-storm-4k.png`](mjolnir-omarchy-storm-4k.png) — Final `3840×2160` (16:9 4K) GPU render with subtle `sebk4c` attribution and embedded PNG metadata.
- [`mjolnir-omarchy-storm-9x10.png`](mjolnir-omarchy-storm-9x10.png) — Reframed `2160×2400` (9:10) edition with the 3D **OMARCHY** stone wordmark and dark-green EL wire resized cleanly to fit the 9:10 width ([preview](preview-9x10.jpg)).
- [`mjolnir-omarchy-storm.blend`](mjolnir-omarchy-storm.blend) / [`mjolnir-omarchy-storm-9x10.blend`](mjolnir-omarchy-storm-9x10.blend) — Full Blender `5.2.2 LTS` scenes (16:9 and 9:10) ready to inspect, relight, or re-render.
- [`scripts/`](scripts/) — Step-by-step procedural Blender Python scripts used to construct and render the scene live (`step1_setup_and_head.py` through `step14_aspect_9x10.py`, `mjolnir_geometry.py`, `render_impact.py`, and `render_4k.py`).

## 16:9 Render Specs

- **Creator:** `sebk4c` (`github.com/SEBK4C`)
- **Software:** Blender `5.2.2 LTS`
- **Engine:** `BLENDER_EEVEE` (`OpenGL` on `NVIDIA GeForce GTX 1070`)
- **Resolution:** `3840 × 2160` (4K, 8-bit sRGB PNG)
- **Sampling:** `64` TAA render samples, `8 px` volumetric tiles, `56` volumetric depth samples, `12` volumetric shadow samples
- **Render Time:** `40.47 s`

## 16:10 and iPhone Render Specs

Both editions use Blender 5.2.2 LTS EEVEE on the NVIDIA GeForce GTX 1070 with 64 render samples, 8 px volume tiles, 32 volume depth samples, and ray tracing off.
