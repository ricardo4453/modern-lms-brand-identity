# Modern LMS Brand Identity

A logo and brand-identity system for a modern learning management system (LMS), generated entirely from code.

![Presentation](final/Nodiq-Brand-Kit/00_Presentation/Nodiq-presentation.png)

> **Nodiq** is a placeholder brand name used to show the system. It is not a registered brand.

## Concept: Pathway Node

Three lesson nodes (open rings) climb along a connected path to a solid teal **goal node**.
The small dip between the second and third node shows that real learning is not a straight line.
The same goal node replaces the dot of the *i* in the wordmark, which ties the symbol and the name together.

| | |
|---|---|
| Primary colour | `#1E3A8A` Path Indigo |
| Accent | `#14B8A6` Spark Teal |
| Ink | `#0F172A` Night Ink |
| Typeface | Plus Jakarta Sans (SIL Open Font License) |

## Contents

| Folder | What it holds |
|---|---|
| [`final/Nodiq-Brand-Kit/`](final/Nodiq-Brand-Kit/) | Final kit: horizontal, stacked and symbol logos in colour, reversed, black and white versions (SVG, EPS, PDF, PNG, JPG), plus the app icon, favicon, palette, typography and a 10-page brand guidelines PDF |
| [`samples/`](samples/) | The three early concept directions (Pathway Node, Open Aperture, Modular Blocks) |
| [`tools/build_brand.py`](tools/build_brand.py) | Builds the whole kit from code |
| [`assets/fonts/`](assets/fonts/) | Plus Jakarta Sans font files and their license |

## Rebuild the kit

Requirements: Python 3 with `fonttools` and `pillow`, Inkscape 1.4 and Google Chrome (Windows paths are set at the top of the script).

```bash
pip install fonttools pillow
py tools/build_brand.py YourBrandName
```

This writes `final/YourBrandName-Brand-Kit/`. All wordmark text is converted to outlines, so the logo files don't need the font installed.

## License

The Plus Jakarta Sans fonts are licensed under the [SIL Open Font License 1.1](assets/fonts/OFL.txt).
