# Laid-back Checker v0.3.1

## Fixes
- Restored the Weather Crosscheck page implementation and its sidebar navigation target.
- Restored hourly ECMWF / NOAA / DWD forecast comparison, model switching, and triple-check view.
- Added transfer of the selected model's 04:00–next-day 04:00 hourly profile to the SWP v2.5 simulator through the existing local save file.
- Restored and guarded lazy page initialization so a module startup error is reported and logged instead of silently breaking navigation. The large SGIS vector geometry is now parsed on a background thread; the raster map appears immediately while vector detail loads.
- Improved the expanded cold-simulator environment section with a bounded scroll area and consistent form sizing to prevent humidity and indoor-measurement controls from being clipped.
- Updated model guidance to explain that Legacy / CE v1 was the original basic cold-weather model, while SWP v2.5 is a separate new model and the first public SWP release.

## Notes
- Weather Crosscheck obtains forecast data from Open-Meteo and requires an internet connection.
- The restriction map remains an offline reference/annotation map; user markings are personal notes and do not determine legal camping permission.
- GUI runtime smoke testing requires Windows with PySide6. Source syntax and automated unit tests are included with this release.
