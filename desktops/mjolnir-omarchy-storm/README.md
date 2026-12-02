# Mjölnir — Omarchy Storm (4K)

[![Mjölnir — Omarchy Storm (4K)](preview.jpg)](mjolnir-omarchy-storm-4k.png)

## Files

- [`mjolnir-omarchy-storm-4k.png`](mjolnir-omarchy-storm-4k.png) — Final `3840×2160` (4K) GPU render with subtle `sebk4c` attribution and embedded PNG metadata.
- [`mjolnir-omarchy-storm.blend`](mjolnir-omarchy-storm.blend) — Full Blender `5.2.2 LTS` scene ready to inspect, relight, or re-render.
- [`scripts/`](scripts/) — Step-by-step procedural Blender Python scripts used to construct and render the scene live (`step1_setup_and_head.py` through `step12_weathered_basalt_and_thin_storm.py`, `mjolnir_geometry.py`, `render_impact.py`, and `render_4k.py`).

## Render Specs

- **Creator:** `sebk4c` (`github.com/SEBK4C`)
- **Software:** Blender `5.2.2 LTS`
- **Engine:** `BLENDER_EEVEE` (`OpenGL` on `NVIDIA GeForce GTX 1070`)
- **Resolution:** `3840 × 2160` (4K, 8-bit sRGB PNG)
- **Sampling:** `64` TAA render samples, `8 px` volumetric tiles, `56` volumetric depth samples, `12` volumetric shadow samples
- **Render Time:** `40.47 s`
