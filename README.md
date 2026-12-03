# Omarchy Desktops by sebk4c

Original 4K desktop wallpapers crafted for [Omarchy](https://omarchy.org), published alongside their full **Blender (`.blend`)** source scenes and procedural build scripts. All future desktops created by **sebk4c** will be published here.

---

## Featured Desktop: Mjölnir — Omarchy Storm (4K)

[![Mjölnir — Omarchy Storm (4K)](desktops/mjolnir-omarchy-storm/preview.jpg)](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-4k.png)

- **4K Wallpaper (`3840×2160` 16:9 PNG):** [mjolnir-omarchy-storm-4k.png](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-4k.png)
- **9:10 Edition (`2160×2400` PNG):** [mjolnir-omarchy-storm-9x10.png](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-9x10.png)
- **16:10 4K Edition (`3840×2400` PNG)** — [Full-size wallpaper](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-16x10-4k.png) · [JPG preview](desktops/mjolnir-omarchy-storm/preview-16x10.jpg)
- **iPhone Edition (`1320×2868` PNG)** — [Full-size wallpaper](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-iphone.png) · [JPG preview](desktops/mjolnir-omarchy-storm/preview-iphone.jpg)
- **Blender Source Scenes (`.blend`):** [16:9](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm.blend) · [9:10](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-9x10.blend) · [16:10](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-16x10.blend) · [iPhone](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-iphone.blend)
- **Procedural Build Scripts:** [scripts/](desktops/mjolnir-omarchy-storm/scripts/)
- **Creator:** **sebk4c** (`github.com/SEBK4C`) — attribution is embedded both subtly in the lower-right corner and in the PNG metadata (`Author`, `Creator`, `Copyright`, `Source`).

---

## Desktops Index

| Desktop | Resolution | Blender File | Scripts | Wallpaper |
| --- | --- | --- | --- | --- |
| [Mjölnir — Omarchy Storm (16:9)](desktops/mjolnir-omarchy-storm/) | `3840×2160` (4K) | [`.blend`](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm.blend) | [scripts/](desktops/mjolnir-omarchy-storm/scripts/) | [4K PNG](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-4k.png) |
| [Mjölnir — Omarchy Storm (9:10)](desktops/mjolnir-omarchy-storm/) | `2160×2400` (9:10) | [`.blend`](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-9x10.blend) | [scripts/](desktops/mjolnir-omarchy-storm/scripts/) | [9:10 PNG](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-9x10.png) |
| [Mjölnir — Omarchy Storm (16:10 4K)](desktops/mjolnir-omarchy-storm/) | `3840×2400` | [`.blend`](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-16x10.blend) | [step 15](desktops/mjolnir-omarchy-storm/scripts/step15_aspect_16x10_4k.py) | [16:10 PNG](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-16x10-4k.png) |
| [Mjölnir — Omarchy Storm (iPhone)](desktops/mjolnir-omarchy-storm/) | `1320×2868` | [`.blend`](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-iphone.blend) | [step 16](desktops/mjolnir-omarchy-storm/scripts/step16_aspect_iphone.py) | [iPhone PNG](desktops/mjolnir-omarchy-storm/mjolnir-omarchy-storm-iphone.png) |

---

## How *Mjölnir — Omarchy Storm* Was Created

This desktop was built end-to-end on a live GPU-passthrough **Omarchy** desktop without manual 3D sculpting:

1. **Live Split-Screen Blender Session:** Blender `5.2.2 LTS` was launched directly on the Omarchy Wayland/Hyprland desktop with a lightweight local Python bridge running inside Blender's main thread so edits could execute live in the viewport while sharing the screen concurrently with another agent.
2. **Multi-Agent Orchestration:** An orchestrator agent inspected the live desktop, set up Blender and GPU rendering, and iteratively directed **Codex** to forge the scene step-by-step across modular Python scripts:
   - **Forged Mjölnir:** Chamfered Uru-metal hammer head, recessed Norse rune panels, triquetra medallions, braided edge trim, sculpted neck collar, spiral leather-wrapped handle, pommel, and braided wrist loop—later refined to stockier MCU proportions.
   - **Fractured Basalt Crater:** Sunken volcanic rock impact basin with radial shatter cracks, upturned basalt slabs, and suspended ejecta debris.
   - **Monolithic 3D Omarchy Wordmark:** Extruded near-black stone **OMARCHY** block lettering spanning the rear horizon.
   - **Volumetric Storm Mist & Lightning Illumination:** Ten procedural impact dust/vapor volumes plus a large two-scale forward-scattering atmospheric mist box intersecting both the **OMARCHY** letters and the hammer, illuminated primarily by hot pink, coral-amber, and violet lightning forks crackling from behind the letters and across the crater floor.
3. **4K GPU Render:** Rendered live in **Blender 5.2.2 LTS (`BLENDER_EEVEE`)** on an **NVIDIA GeForce GTX 1070** (`OpenGL` backend) at `3840×2160` (`64` render samples, `8 px` volumetric tiles, `56` volume depth samples) in **39.85 seconds**.

---

> **Subnote — Computer Control on Omarchy (Coming Soon):**
> This workflow was built while developing a new approach to **computer control on Omarchy** powered by the new **decision model from Liquid AI** for fast visual desktop understanding, UI grounding, and always-on safety/audit guardrails directly on live Omarchy desktops. The computer control interface itself is **not published yet — coming soon**.

---

## Attribution

Created by **sebk4c** ([github.com/SEBK4C](https://github.com/SEBK4C)). Feel free to use these wallpapers on your Omarchy desktop or inspect and remix the `.blend` scenes with attribution to **sebk4c**.
