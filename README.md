# Z Auto Instance Offset (Z_AIO)

Version 0.2.1

Install the z_aio folder as a legacy add-on (Blender 3.2+) or package its contents as an Extension (4.2+). Open View3D > Sidebar > Z_AIO.

## Presets

The default preset Near 2D uses X Min, Y Min and Z Zero.
The Presets dropdown selects a saved preset. An asterisk after the selected preset name indicates unsaved changes. Custom* is used only when no saved preset is selected. Use + (Save as New Preset) to create a separate preset, the save icon (Save Preset Changes) to update the selected preset, the pencil (Rename Preset) to rename, and the trash icon (Delete Preset) to delete after confirmation. If no saved preset is selected, the save icon creates a new preset instead. Names must be unique. Rename and delete are available whenever a saved preset is selected. Deleting a preset keeps the current settings. Presets are saved immediately to the Blender user config directory under z_aio/presets.json, independently of the blend file. The current source is scene-specific and is not part of a preset.

## Set Offset

Choose Selected Objects, Selected Collections or All Collections in the source dropdown, then click Set Offset.

Average uses the mean of root origins. Manual chooses the real root origin closest to the normalized target on Min/Max axes; Average and Zero override individual coordinates. Only leaf collections are processed. Existing instances may shift. Parent filtering ignores descendants of ancestors in the same collection. Selection from all Outliners in the current window is combined. All Collections scans the file, including unused collections. No handlers or timers.

## Tests

Run python test_zaio.py to exercise the standalone preset store and calculation helpers. Blender 5.3 user testing confirmed the 0.1.0 calculation behavior. The 0.2.0 workflow was confirmed by the user in Blender 5.3. The 0.2.1 preset UI changes still need in-app validation.
