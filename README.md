# Z Auto Instance Offset (Z_AIO)

Version 0.1.0 — initial implementation, not runtime tested.

Install the z_aio folder as a legacy addon (Blender 3.2+) or package its contents as an Extension (4.2+). Open View3D > Sidebar > Z_AIO.

Average uses the mean of root origins. Manual chooses the real root origin closest to the normalized target on Min/Max axes; Average and Zero override individual coordinates. Default preset Ближний2Д: Min X, Min Y, Zero Z. Only leaf collections are processed. Existing instances may shift. Parent filtering ignores descendants of ancestors in the same collection. Selection from all Outliners in the current window is combined. All Collections scans the file, including unused collections. No handlers or timers.

Compatibility targets are provisional until Blender testing.
