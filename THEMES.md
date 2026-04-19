# Adding a theme

Themes live in the `themes/` folder as plain JSON files.  
The launcher picks them up automatically — no code changes needed.

---

## How to create a new theme

1. Copy an existing file as your starting point:

```bash
cp themes/dark.json themes/solarized.json
```

2. Edit the `_meta` block at the top:

```json
"_meta": { "name": "Solarized", "author": "your name or GitHub handle" }
```

The `"name"` value is what appears in the theme dropdown in SETTINGS.

3. Replace the color values. All values must be 6-digit hex colors (`#rrggbb`).

4. Save the file, go to **SETTINGS → theme**, select your theme, and click **SAVE SETTINGS**. The theme applies immediately.

---

## Color roles

| Key | Role |
|---|---|
| `BG` | Main window and panel background |
| `BG2` | Input fields, buttons, cards |
| `BG3` | Hover state background |
| `FG` | Default text color |
| `BRIGHT` | Emphasized text (titles, active items) |
| `GREEN` | Primary accent — section headers, active tabs, ping dot |
| `DIM` | Muted text — timestamps, hints, inactive labels |
| `BORDER` | Dividers and input borders |
| `SIGNAL` | Secondary accent — TERMINAL section, info elements |
| `RED` | Error state — failed ping, delete button hover |
| `ORANGE` | Warning accent — BROWSER section |
| `PURPLE` | DAILY section accent |
| `WHITE` | Brightest text — used on hover states |

---

## Shipped themes

| Name | File | Description |
|---|---|---|
| Dark | `themes/dark.json` | Default dark theme with green accent |
| Light | `themes/light.json` | Light background with muted accents |
| Nord | `themes/nord.json` | Cool blue-grey palette inspired by Nord |

---

## Submitting a theme

Open a pull request against the `dev` branch with your new `themes/xx.json` file.  
Please include your name or handle in the `_meta.author` field.
