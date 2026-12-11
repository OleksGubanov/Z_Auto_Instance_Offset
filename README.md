# Z Auto Instance Offset (Z_AIO)

A compact Blender add-on for quickly setting collection instance offsets based on the contents of each collection.

[Download latest release](https://github.com/OleksGubanov/Z_Auto_Instance_Offset/releases/latest)

## Features

- Calculate offsets from root object origins; ignore child objects.
- Set X, Y and Z independently: **Min**, **Max**, **Average** or **Zero**.
- Reusable presets: **Near 2D** (Min, Min, Zero) and **Average** (Average, Average, Average).
- Create, update, rename and delete presets.
- Process selected objects, selected collections in the Outliner, or all collections. Only leaf collections are processed.
- Presets, current axis choices and collection source are saved automatically across Blender sessions and projects.

## Installation

Download the Extension ZIP for Blender 4.2+ or the Legacy ZIP for Blender 3.2–4.1. Install it through Blender Preferences, enable the add-on and open the 3D Viewport sidebar (N) > Z_AIO.

Choose a preset or adjust the axes, choose a collection source and click **Set Offset**. Existing collection instances may shift when their source collection offset changes.

The original workflow was tested by the author in Blender 5.3. Older Blender versions are API compatibility targets. The 1.0.1 persistence changes have automated tests and need an in-Blender restart check.

## Settings

Settings are stored locally in the add-on's user data directory, outside blend files and the installed code. Legacy preset files are migrated without deleting them. Unsaved preset edits are remembered across sessions, but the preset itself changes only when you save it.

## License

[GPL-3.0-or-later](LICENSE) · Developed by **Zingless**.
