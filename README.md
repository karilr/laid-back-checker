# Laid-back Checker v0.1.3

Windows desktop toolkit for camping and backpacking.

## Included modules
- Weather Crosscheck: hourly comparison of temperature, wind, gusts, precipitation, humidity and snowfall across Open-Meteo ECMWF, NOAA GFS and DWD ICON models.
- Gear Manager: local gear inventory, packed-weight total, estimated packing volume, and separate gear-set save/load/delete controls.
- Personal calibration records: post-trip cold-feeling scores (0–4), selective deletion, CE v1 and SWP v1 calibration status.
- Cold Simulator: SWP v1 is the default assessment model; CE v1 remains available for historical comparison.
- Condensation Checker: dew-point-based condensation-risk reference.
- Camp Restriction Map: lightweight offline raster map with locally saved annotations. It does not automatically identify legal camping-ban areas.
- Camping Guide: searchable glossary for common camping and backpacking terms.
- Settings: JSON data backup and restore.

## Cold Simulator model selection

- **SWP v1 (default):** evaluates the sleeping-bag Comfort / Limit / Extreme bands, assesses sleeping-pad R-value as a separate limiting factor, and displays environment cautions. The product-label US R-value reference bands are R<4.0 (below the winter baseline), R4.0–5.4 (winter baseline), and R≥5.5 (severe-cold recommended equipment band). These are equipment reference categories, not universal safety thresholds. R-value is never converted into °C.
- **CE v1 (previous model):** retains the earlier sleeping-bag temperature comparison and its existing personal-calibration calculation. Existing CE v1 data and coefficients remain separate from SWP v1.
- Both models are reference tools. Neither predicts core body temperature, hypothermia onset, nor guarantees outdoor-sleep safety.

## SWP v1 personal Ridge calibration

`swp_personal_calibration.py` contains a separate Ridge regression model trained only on SWP v1 records with a post-trip observed cold-feeling score (0–4) and the SWP feature schema. The model uses:

1. Forecast minimum temperature minus sleeping-bag Comfort temperature (°C).
2. Manufacturer-facing pad R-value (US scale).
3. The maximum of recorded mean wind and gust (m/s).
4. User-entered cold-sensitivity index (0–4).

Predictors are standardized using the training records. Ridge regression uses an unpenalized intercept and a provisional regularization setting (α=1.0). A minimum of 20 eligible records is a conservative product gate, not a statistically validated sample-size guarantee. The model requires variation in at least two predictors. Its output is a bounded estimate of the user's reported cold-feeling score, not a physical temperature or risk score. It is shown separately and does **not** change the SWP v1 equipment verdict or warnings. No prediction-accuracy claim is made without independent validation.

## CE v1 history migration

On opening the Cold Simulator, eligible CE v1 / legacy records are copied into new SWP v1 reassessment records. The original CE v1 records and their stored verdicts are preserved unchanged. Reassessed copies are tagged with migration metadata and the source verdict. CE feature arrays are never reused as SWP features; the SWP feature schema is rebuilt only from raw saved inputs. Records missing required values can still be preserved as reassessment copies, but they are excluded from Ridge training. The migration is idempotent and creates a timestamped backup of `my_save.json` before writing newly converted records.

## Data separation

- The internal historical identifier `legacy` is retained for backward compatibility and displayed as **CE v1**.
- CE v1 Ridge calibration uses only CE v1 / legacy records and the original `features` field.
- SWP v1 Ridge calibration uses only `prediction_model="swp_v1"` records and `swp_features_v1`.
- CE source records remain in the history after migration; SWP reassessments are additional records, not replacements.
- Deleting a record removes only that record; calibration is recomputed from the remaining eligible records.

## Local data and privacy

The app stores personal data in the operating system's application-data directory as `my_save.json`. It is not uploaded by the app. Weather requests send the selected place's latitude/longitude and forecast parameters to Open-Meteo. No account or API key is required for the free non-commercial service; follow Open-Meteo attribution and terms when distributing.

## Build on GitHub Actions

Push the project to the `main` branch or manually run **Build Windows EXE** from the Actions tab. Download the artifact named `Laid-back-Checker-Windows-v0.1.3` after the workflow succeeds.

## Tests

Run the lightweight engine, personal-calibration and migration tests from the project root:

```bash
python -m unittest discover -s tests -v
python -m py_compile main.py swp_v1_engine.py swp_personal_calibration.py
```

## Limitations

SWP v1 remains a reference assessment rather than a validated safety or medical predictor. The R4.0 and R5.5 bands are equipment-reference categories, and the below-R4.0 verdict adjustment remains a conservative product rule pending field validation. Environmental thresholds are heuristics and should not be interpreted as calibrated heat-loss coefficients. The Ridge model estimates subjective post-trip reports only; its feature set, minimum-record gate and regularization strength require validation on independent trip data. PySide6 GUI behavior must be verified in the Windows build environment.

## Historical v0.1.2 notes

- Packing volume is a geometric estimate; actual packed shapes and compression may differ.
- Map background and land mask are pre-rendered PNG assets; user annotations are stored separately.
- Heavy modules are created on first use rather than at application startup.
- Personal calibration records can be selected and deleted independently of other saved data.
- The previous model is now named CE v1 and is retained for historical comparison; SWP v1 is the default model.

## Windows icon and build

`assets/app_icon.ico` is used for the PyInstaller executable icon. The same app mark is used for the Qt window and taskbar.
