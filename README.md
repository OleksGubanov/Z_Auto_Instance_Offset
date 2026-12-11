# Z Auto Instance Offset (Z_AIO)

Version 1.0.0

## Installation

Download the appropriate ZIP from [GitHub Releases](https://github.com/OleksGubanov/Z_Auto_Instance_Offset/releases/latest):

- Extension: Blender 4.2 and later. Use Preferences > Add-ons > Install from Disk.
- Legacy: Blender 3.2–4.1. Install the legacy ZIP through Add-ons preferences.

Enable the add-on if needed. Open 3D Viewport > Sidebar (N) > Z_AIO.

The workflow was confirmed by the author in Blender 5.3. Earlier versions are compatibility targets, not individually runtime-tested.

## Presets

The default preset Near 2D uses X Min, Y Min and Z Zero.
The Presets dropdown selects a saved preset. An asterisk after the selected preset name indicates unsaved changes. Custom* is used only when no saved preset is selected. Use + (Save as New Preset) to create a separate preset, the save icon (Save Preset Changes) to update the selected preset, the pencil (Rename Preset) to rename, and the trash icon (Delete Preset) to delete after confirmation. If no saved preset is selected, the save icon creates a new preset instead. Names must be unique. Rename and delete are available whenever a saved preset is selected. Deleting a preset keeps the current settings. Presets are saved immediately to the Blender user config directory under z_aio/presets.json, independently of the blend file. The current source is scene-specific and is not part of a preset.

## Set Offset

Choose Selected Objects, Selected Collections or All Collections in the source dropdown, then click Set Offset.

Average uses the mean of root origins. Manual chooses the real root origin closest to the normalized target on Min/Max axes; Average and Zero override individual coordinates. Only leaf collections are processed. Existing instances may shift. Parent filtering ignores descendants of ancestors in the same collection. Selection from all Outliners in the current window is combined. All Collections scans the file, including unused collections. No handlers or timers.

## Tests

Run python test_zaio.py to exercise the standalone preset store and calculation helpers. Blender 5.3 user testing confirmed the 0.1.0 calculation behavior. The 0.2.0 workflow was confirmed by the user in Blender 5.3. The 0.2.1 preset UI was accepted by the user in Blender 5.3; 1.0.0 preserves that implementation.

## Building and releasing

Run `python3 test_zaio.py` and `python3 scripts/build_release.py` with Python 3.11 or later. The Release workflow builds both ZIPs, runs tests, verifies package contents and publishes the version from the manifest. It can also be started manually from the Actions tab on main. Pushes to main trigger publication only for explicit release commits that change the manifest.

## License

GPL-3.0-or-later, matching the Blender Extension manifest. See [LICENSE](LICENSE).
