# Changelog

## 1.0.0
- First stable release, promoted from the user-accepted 0.2.1 implementation.
- No changes to offset calculations, preset behavior or panel layout.
- Automated release tests, installable Extension and Legacy ZIP packaging, and GitHub Release publication.
- Include the full GPL-3.0 license text matching the existing GPL-3.0-or-later manifest.

## 0.2.1
- Preserve the selected preset name and mark unsaved changes with an asterisk.
- Separate Save as New Preset, Save Preset Changes, Rename Preset and Delete Preset operators with specific tooltips.
- Save icon creates a preset only when no saved preset is selected; otherwise it saves changes to the current preset.
- Use a trash icon and confirmation for deletion; keep current offset settings.
- Calculation core and existing preset file format unchanged.

## 0.2.0
- English-only built-in UI and preset name Near 2D.
- Persistent presets: select, create, update, rename, delete, custom state.
- Compact per-axis controls with extra space for Average.
- Source dropdown and a single Set Offset button.
- Existing calculation core unchanged.
- Standalone preset and calculation tests.

## 0.1.0
Initial implementation. Calculation behavior confirmed by the user in Blender 5.3.
