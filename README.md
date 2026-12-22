# Laid-back Checker v0.1.2

Windows desktop toolkit for camping and backpacking.

## Included modules
- Weather Crosscheck: hourly triple-check of temperature, wind, gusts, precipitation probability/amount, humidity and snowfall across Open-Meteo ECMWF, NOAA GFS and DWD ICON models; each metric cell shows all available model values.
- Gear Manager: local gear inventory, packed-weight total, estimated packing volume, and separate save/load/delete controls for gear sets.
- Personal calibration records: checkbox-based selective deletion and full deletion, with recalculation after changes.
- Cold Simulator: conservative sleeping-system reference check (not a safety guarantee).
- Condensation Checker: dew-point-based condensation risk reference.
- Camp Restriction Map: lightweight offline raster map based on 2025 Q2 SGIS administrative boundaries, with locally saved personal annotations. It does not automatically identify legal camping-ban areas.
- Camping Guide: searchable glossary for common beginner camping and backpacking terms.
- Settings: JSON data backup and restore; full local-data deletion also removes map annotations and saved gear sets.


## Design and efficiency
- Visual priority: readable, clear, minimal, and consistent across modules.
- Details that are not needed every time are progressively disclosed instead of being shown all at once.
- Pages are created when first opened to reduce startup time and idle memory.
- The map is pre-rendered into compact offline assets; its editable overlay is rendered separately with fixed opacity.
- Stroke samples are distance-filtered and only the changed canvas region is refreshed.
- Packed-weight changes update the total without rebuilding the entire gear list.

## Cold Simulator model selection
- **Legacy model (default):** preserves the existing Comfort / Limit / Extreme sleeping-bag temperature comparison. Mat R-value and body/environment details are shown as reference information or cautions; they do not change the legacy verdict.
- **SWP v1 · BETA:** the *Severe Cold Weather Prediction Model*. It starts with the same sleeping-bag temperature band, then evaluates pad insulation as a separate limiting factor. On the common manufacturer-facing US/ASTM-style R-value scale: below R4.0 is **below the winter baseline** and triggers one conservative grade downgrade; R4.0–5.4 **meets the winter baseline**; R5.5 or above **meets the severe-cold recommended line**. The higher band does not automatically promote the overall verdict. R-value is never converted directly into °C. Wind, wetness, precipitation, ventilation, and personal sensitivity are shown as cautions rather than unverified numeric penalties. Height, weight, and average temperature are not numerically adjusted in SWP v1 yet.
- SWP v1 records are tagged separately and are not mixed into legacy personal calibration. The SWP-specific calibration is not active yet.
- SWP v1 is an experimental reference model, not a validated safety or medical predictor. Its R-value bands are equipment-assessment reference lines, not universal guarantees of safe use.


## Local data and privacy
The app stores personal data in the operating system's application-data directory as `my_save.json`. It is not uploaded by the app. Weather requests send the selected place's latitude/longitude and forecast parameters to Open-Meteo. No account or API key is required for the free non-commercial service; follow Open-Meteo attribution and terms when distributing.

## Build on GitHub Actions
Push the project to the `main` branch or manually run **Build Windows EXE** from the Actions tab. Download the artifact named `Laid-back-Checker-Windows-v0.1.2` after the workflow succeeds.

## Limitations
The cold and condensation modules use simplified reference heuristics, not validated physiological or fabric-condensation models. Forecast model availability and coverage may vary. The restriction map is an offline reference image derived from SGIS 2025 Q2 administrative boundaries. Red annotations are user-created personal notes, not official legal determinations. The app does not yet include verified legal camping-ban polygons. Fire/cooking-only restrictions and trail/access closures are not automatically classified.


## 통합 작업 메모
- 장비 등록은 카테고리별 입력 항목(텐트 계절, 매트 R-value, 침낭 Comfort/Limit/Extreme, 배낭 용량/크기)을 제공합니다.
- 날씨 조회는 선택 장소의 고도를 API 요청에 전달하고, 시간별 기온·바람·강수·습도·적설을 표시합니다.
- 개인 데이터 백업/복원은 `my_save.json` 전체를 대상으로 합니다.
- 혹한기 판정은 침낭 Comfort/Limit와 환경 조건을 비교하는 참고 도구이며, 체온·저체온증 예측 모델이 아닙니다.
- 야영 제한 지도는 국가데이터처 SGIS 2025년 2분기 시군구 경계 252개를 내장합니다. 법적 야영 금지와 정확한 공간 경계가 모두 확인된 곳만 빨간색 대상이며, 현재 해당 금지 폴리곤은 아직 내장되지 않아 모든 구역은 회색입니다. 화기·취사만 제한되거나 입산·탐방로가 통제된 곳은 제외합니다.
- PySide6 런타임 GUI 검증은 별도 Windows 빌드 환경에서 수행해야 합니다.


## 통합 작업 메모
- 7차 이후: 장비 입력 다이얼로그와 장비 관리자 호출부 연결 오류 수정.
- 혹한기 시뮬레이터 진입 시 장비 목록을 다시 불러오도록 개선.
- 현재 단계는 소스 정적 점검이며, PySide6 GUI 런타임 검증은 Windows 빌드 후 진행해야 합니다.


### Windows 아이콘
- `assets/app_icon.ico`를 PyInstaller `--icon` 입력으로 사용하여 EXE 파일 탐색기 아이콘에 적용합니다.
- 같은 삼각형 아이콘을 Qt 창과 작업표시줄에도 지정합니다.

## v0.1.2 notes
- Packing volume is a geometric estimate: cylinder uses length and diameter; rectangular mode uses length × width × height. Real packed shapes and compression may differ.
- Map background and land mask are pre-rendered as compact PNG assets; user annotations are a separate layer with constant opacity, so overlapping strokes do not become darker.
- Heavier modules are created on first use rather than at application startup.
- The map no longer decodes and rebuilds 252 vector boundary geometries at runtime.
- Personal calibration records can be selected and deleted independently of other saved data.
- The legacy cold-simulator calculation engine remains the default and is unchanged. SWP v1 is available as an optional beta comparison model.


## Navigation and UI update
- The home page is intentionally blank; click the triangle logo to return home.
- Sidebar labels use a larger readable size and include the searchable Camping Guide.
- Gear-set deletion removes only the selected saved set and never alters the current gear list.
- Map PNG assets are normalized to true-colour formats and the whole assets folder is bundled in the Windows build.


## v0.1.2 UI / backup refinements

- Home remains a clean landing screen; navigation is accessed from the sidebar.
- Sidebar navigation uses consistent monochrome line icons, grouped modules, and a compact Settings item at the bottom.
- Cold Simulator page title uses the English module name `COLD SIMULATOR`.
- A user-selected backup file path can be remembered and reused for future backups.

## SWP v1 beta module

`swp_v1_engine.py` contains the **Severe Cold Weather Prediction Model (SWP v1)**. The Cold Simulator keeps the legacy evaluator selected by default; users can switch to `SWP v1 · BETA` for a comparison. SWP v1 begins with the sleeping-bag temperature band and evaluates pad R-value separately using three model reference lines on the manufacturer-facing US/ASTM-style scale: below R 4.0 (below winter baseline), R 4.0–5.4 (winter baseline), and R 5.5 or above (severe-cold recommended line). Below R 4.0 triggers one conservative grade downgrade; R 5.5 or above does not automatically promote the overall result. R-value is not converted into °C. Environmental factors remain separate cautions until defensible conversion data is available. These are SWP v1 equipment-assessment reference lines, not universal safety guarantees. SWP v1 records remain separate from legacy personal calibration.


## SWP v1 baseline tests
Run the lightweight baseline regression tests from the project root with:
```bash
python -m unittest discover -s tests
```
