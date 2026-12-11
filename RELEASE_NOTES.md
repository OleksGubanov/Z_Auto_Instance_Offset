# Z Auto Instance Offset (Z_AIO) v1.0.0

First stable release of the compact Blender add-on for assigning Collection Instance Offset from object origins.

## Features

- Average and Manual modes with independent Min, Max, Average and Zero axis settings.
- Root-object origins; descendants do not contribute additional origins.
- Process selected objects, selected Outliner collections or all collections; leaf collections only.
- Persistent presets, including Near 2D (X Min, Y Min, Z Zero).
- Save as New Preset, Save Preset Changes, Rename Preset and Delete Preset.
- Unsaved changes indicated by an asterisk.
- Undo for offset operations; no background handlers or timers.

## Downloads

| Package | Blender |
| --- | --- |
| Extension | 4.2+ |
| Legacy | 3.2+ |

Install the appropriate ZIP through Blender Preferences, then open the 3D Viewport sidebar (N) > Z_AIO.

The author accepted the 0.2.1 workflow in Blender 5.3. Version 1.0.0 retains the same offset and preset implementation. Older Blender versions are compatibility targets, not individually runtime-tested.

Note: changing a collection's instance offset may move existing collection instances relative to their instance origins.

License: GPL-3.0-or-later.
