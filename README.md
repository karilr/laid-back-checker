# Laid-back Checker v0.3.1

Windows desktop toolkit for camping and backpacking. This release introduces **SWP v2.5** as the active integrated cold-weather assessment model. **Legacy (formerly labeled CE v1)** and earlier **SWP v1** records remain available as read-only historical data. SWP v2.5 is the first publicly released SWP model.

## Included modules

- Weather Crosscheck: hourly comparison of temperature, wind, gust, precipitation, humidity and snowfall across Open-Meteo ECMWF, NOAA GFS and DWD ICON models.
- Gear Manager: local gear inventory, packed-weight total, estimated packing volume, and separate gear-set save/load/delete controls.
- Personal calibration records: SWP v2.5 post-trip cold-experience observations (1–8), progress display, manual re-rating of migrated historical experiences, and selective deletion. Earlier SWP v2 and CE v1 records remain separately preserved.
- Tent metadata: save manufacturer-listed occupancy (1P / 2P / 3P / 4P+) and wall construction; the Cold Simulator loads registered tent details and separately compares actual occupancy. Capacity overflow is contextual guidance, not an automatic cold-suitability score penalty.
- Cold Simulator: SWP v2.5 integrates bag/pad boundaries, hourly night-weather exposure diagnostics, user context, tent metadata, and optional measured indoor temperature/humidity for indoor-air dew-point calculation only; older models remain historical.
- Camp Restriction Map: offline SGIS boundary map with background-loaded vector redraw while zoomed (up to 400%), pan, and locally saved annotations. It does not automatically identify legal camping-ban areas.
- Camping Guide: searchable glossary for common camping and backpacking terms.
- Settings: JSON data backup and restore.

## SWP v2.5 integrated assessment (active)

`swp_v25_engine.py` is the active engine for new cold-weather assessments. It combines:

- Manufacturer sleeping-bag Comfort / Limit / Extreme boundaries and pad US R-value classification. It does not infer a bag R-value from ISO temperature labels or convert pad R-value into degrees Celsius.
- Hourly night-weather profile (18:00–09:00) imported from Weather Crosscheck. It reports covered hours, minimum / time-weighted mean temperature, hours below Comfort and degree-hours below Comfort (°C·h). Gaps longer than 1.5 hours are not interpolated.
- Wind, gust, humidity, precipitation / snowfall, ground, shelter, ventilation, bag wetness, clothing, actual occupancy, tent rated capacity and wall construction as separate warnings or diagnostics.
- Optional height / weight context using the Gehan–George BSA equation. This does not alter the suitability grade without validated coefficients.
- Optional measured tent-interior temperature and humidity. When both are supplied, the Magnus equation calculates the indoor-air dew point only. The app does not classify condensation risk, predict condensation occurrence or estimate condensate volume.
- Separate SWP v2.5 field records and eight-level post-trip experience ratings. SWP v2 and CE v1 records are not silently relabeled or included in the new learner. The result also shows input completeness, not statistical prediction confidence.

The five-level verdict conservatively reuses the known sleeping-bag / pad boundary gate from SWP v2. The new time-profile, weather, human-context and moisture features add explainable diagnostics; they are not unvalidated temperature penalties. This is an integrated **screening/reference model**, not a validated physiological heat-balance simulator.

### SWP v2.5 scope and limits

The model does not predict body-core temperature, hypothermia onset, survival time, condensation occurrence, condensation risk level or condensate volume. The indoor dew point is a calculation from measured indoor air temperature and relative humidity only; it is not used to infer tent-fabric surface conditions. ISO bag labels are standardized boundary references, not intrinsic sleeping-bag R-values. ASTM pad R-value is kept separate. External convection coefficient is shown only as a diagnostic. Field experiments and independent validation are still required before quantitative physiological claims can be made.

## Cold Simulator historical model reference

### SWP v2 (historical reference)

SWP v2 uses a five-level, multi-constraint assessment:

1. **여유 있음**
2. **적합**
3. **주의 필요**
4. **위험**
5. **부적합**

An **평가 불가** state is separate when required information is missing or invalid. Sleeping-bag ISO temperature ratings (Comfort / Limit / Extreme), sleeping-pad US R-value, equipment fit when a manufacturer maximum-user-height specification is explicitly entered, and environmental warnings are evaluated separately. The weakest constraint limits the overall assessment. The assessment is not a prediction of core body temperature or hypothermia and is not a guarantee of safe sleep.

Pad reference bands remain product categories only: R<4.0 (below the winter equipment baseline), R4.0–5.4 (winter baseline), and R≥5.5 (higher-insulation severe-cold reference band). These are not universal safety thresholds. R-value is never converted to °C. The pad thresholds and five-level mapping require field validation.

Wind, humidity, precipitation and shelter exposure are not converted into unsupported fixed temperature penalties. Wind speed, gust, humidity, temperature, pad R-value and cold sensitivity are retained for personal-history analysis. Height is used for a fit warning only when the sleeping-bag item includes a manufacturer-provided maximum-user-height value. Weight is stored as context but is not used as an unvalidated cold-resistance coefficient.

### Eight-level post-trip experience scale

After a SWP v2 assessment, a user can record one of eight ordered outcomes:

1. Warm and comfortable
2. Normal
3. Slightly cool
4. Chilly / shivery
5. Woke because of cold
6. Very cold / repeated sleep disruption
7. Too cold for normal sleep
8. Sleep or camp stopped because of cold

Level 8 is for a sleep/camp interruption specifically caused by cold, not an unrelated reason. These are subjective experience labels, not medical states.

### SWP v2 personal calibration

`swp_v2_personal_calibration.py` builds a separate ordinal personal model from complete SWP v2 records that contain both the eight-level user observation and the required predictors:

- Forecast minimum temperature minus sleeping-bag Comfort temperature (°C).
- Forecast average nighttime temperature minus Comfort (°C).
- Sleeping-pad US R-value.
- Mean wind speed (m/s).
- Wind gust (m/s).
- Relative humidity (%).
- User-entered cold-sensitivity index (0–4).

The model uses seven cumulative Ridge fits for the ordered 1–8 outcome, followed by a monotonicity correction. It reports a ranked category estimate, not calibrated probabilities. It does not change the five-level SWP v2 suitability result or warnings. Conditions outside the training feature ranges are not extrapolated.

The initial product gate is 30 complete eligible records, at least three observed experience levels, and variation in at least three predictors. This is a conservative product rule, **not a validated statistical sample-size guarantee**. The record screen shows eligible-record progress, experience-level diversity and predictor diversity. More records do not automatically mean more accurate estimates; coverage of different temperatures, gear combinations and weather conditions also matters. No prediction-accuracy claim is made without independent validation.

### CE v1 and SWP v1 historical-record migration

When the Cold Simulator opens, earlier CE v1 / legacy and SWP v1 records are copied into separate SWP v2 reassessment records. The original rows and original verdicts are preserved. Migration is idempotent and creates a timestamped backup of `my_save.json` before writing newly converted rows.

Historical 0–4 experience scores are **not automatically converted** to the new 1–8 scale because the meanings are not directly equivalent. The original score is retained as historical metadata. A user may select a migrated record and use **과거 기록 8단계 재지정** to rate the remembered experience using the new scale. If the user does not remember reliably, the score should remain unassigned. Records without the required environmental and equipment inputs may be reassessed only partially or excluded from personal calibration.

CE feature arrays and SWP v1 feature arrays are not reused as SWP v2 predictors. The v2 feature schema is rebuilt from raw saved inputs. Historical ratings are eligible for v2 training only after the user explicitly assigns an 1–8 experience level and the complete v2 inputs are present.

### Legacy · formerly CE v1 (read-only historical model)

The original basic cold-weather model was later labeled CE v1. Legacy retains the earlier sleeping-bag temperature comparison and its existing 0–4 personal-calibration calculation only for historical reference. New CE v1 assessments are disabled. Existing CE results, coefficients and records remain preserved and are not mixed with SWP v2.

## Data separation and migration safety

- The internal historical identifier `legacy` is retained for backward compatibility. It refers to the original basic cold-weather model, later labeled **CE v1**, and is now presented as **Legacy · CE v1**.
- CE v1 is read-only in the product: the CE button opens an archive notice and cannot start a new CE assessment. Historical CE calibration summaries may be shown for reference, using only CE v1 / legacy records and the original `features` field; they are never used by SWP v2.
- SWP v1 historical records retain their old 0–4 scale and are shown as preserved history unless copied and re-rated for SWP v2.
- SWP v2 ordinal Ridge calibration uses only records tagged `prediction_model="swp_v2"` with `swp_features_v2` and an explicit 1–8 target.
- Each migrated copy stores its source model, migration identifier, source verdict and reassessment status. Source rows are never overwritten.
- Deleting a record removes only that record; calibration is recomputed from the remaining eligible data.

## Local data and privacy

The app stores personal data in the operating system's application-data directory as `my_save.json`. It is not uploaded by the app. Weather requests send the selected place's latitude/longitude and forecast parameters to Open-Meteo. No account or API key is required for the free non-commercial service; follow Open-Meteo attribution and terms when distributing.

## Camp Restriction Map interaction

The offline map supports wheel / toolbar zoom to 400%, double-click zoom, `+` / `-` / `0` keyboard shortcuts while focused, and right- or middle-button drag to pan. Left-button drag paints or erases. When zoomed, the app redraws the bundled SGIS boundary geometry as vector paths rather than simply enlarging the base PNG. User annotations remain in normalized map coordinates and are clipped to the land mask. The boundary data is simplified by about 100 m, so fine-grained local boundaries are not restored by zooming. This map is a personal annotation aid, not a legal determination of where camping is permitted.

## Build on GitHub Actions

Push the project to the `main` branch or manually run **Build Windows EXE** from the Actions tab. Download the artifact named `Laid-back-Checker-Windows-v0.3.1` after the workflow succeeds.

## Tests

Run the engine, personal-calibration and migration tests from the project root:

```bash
python -m unittest discover -s tests -v
python -m py_compile main.py swp_v2_engine.py swp_v2_personal_calibration.py swp_v25_engine.py tent_metadata.py korea_map_data.py
```

## Limitations

SWP v2.5 remains a reference assessment rather than a validated safety or medical predictor. The R4.0 and R5.5 bands are equipment-reference categories, not universal safe-temperature limits. Environmental warnings do not quantify actual heat loss. The ordinal Ridge model estimates subjective post-trip reports only; its predictor set, 30-record product gate, regularization strength and field usefulness require validation on independent trip data. The app does not calculate body-core temperature or hypothermia onset. PySide6 GUI behavior and Windows packaging must be verified in the Windows build environment.

## Historical models

- **CE v1**: previous cold engine, retained read-only for historical results and its own separate historical calibration.
- **SWP v1**: previous assessment model. Its executable engine and SWP v1-only calibration module have been removed. Historical SWP v1 records remain in the data store and are copied/reassessed by the SWP v2 migration routine; original rows and old 0–4 ratings are preserved.
