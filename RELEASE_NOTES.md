# Z Auto Instance Offset v1.0.1

A compact Blender add-on for quickly setting collection instance offsets from the contents of each collection.

- One panel: choose Min, Max, Average or Zero independently for X/Y/Z.
- Near 2D and Average presets, with create, save, rename and delete controls.
- Selected Objects, Selected Collections or All Collections; leaf collections only.
- Presets, current settings and source persist across sessions and projects.
- Existing presets are migrated without deleting the original file.

Install the Extension ZIP for Blender 4.2+ or the Legacy ZIP for Blender 3.2+. Open 3D Viewport > Sidebar > Z_AIO.

Automated tests cover calculation, migration, restart persistence and safe storage. The revised UI and actual Blender restart still require in-app verification. Existing instances can shift when collection offsets change.

Developed by Zingless. GPL-3.0-or-later.
