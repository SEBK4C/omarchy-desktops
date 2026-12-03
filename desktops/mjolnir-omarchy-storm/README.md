# Mjölnir — Omarchy Storm (4K)

[![Mjölnir — Omarchy Storm (4K)](preview.jpg)](mjolnir-omarchy-storm-4k.png)

## Files

- [`mjolnir-omarchy-storm-4k.png`](mjolnir-omarchy-storm-4k.png) — Final `3840×2160` (16:9 4K) GPU render with subtle `sebk4c` attribution and embedded PNG metadata.
- [`mjolnir-omarchy-storm-9x10.png`](mjolnir-omarchy-storm-9x10.png) — Reframed `2160×2400` (9:10) edition with the 3D **OMARCHY** stone wordmark and dark-green EL wire resized cleanly to fit the 9:10 width ([preview](preview-9x10.jpg)).
- [`mjolnir-omarchy-storm.blend`](mjolnir-omarchy-storm.blend) / [`mjolnir-omarchy-storm-9x10.blend`](mjolnir-omarchy-storm-9x10.blend) — Full Blender `5.2.2 LTS` scenes (16:9 and 9:10) ready to inspect, relight, or re-render.
- [`scripts/`](scripts/) — Step-by-step procedural Blender Python scripts used to construct and render the scene live (`step1_setup_and_head.py` through `step14_aspect_9x10.py`, `mjolnir_geometry.py`, `render_impact.py`, and `render_4k.py`).

## Render Specs

- **Creator:** `sebk4c` (`github.com/SEBK4C`)
- **Software:** Blender `5.2.2 LTS`
- **Engine:** `BLENDER_EEVEE` (`OpenGL` on `NVIDIA GeForce GTX 1070`)
- **Resolution:** `3840 × 2160` (4K, 8-bit sRGB PNG)
- **Sampling:** `64` TAA render samples, `8 px` volumetric tiles, `56` volumetric depth samples, `12` volumetric shadow samples
- **Render Time:** `40.47 s`
