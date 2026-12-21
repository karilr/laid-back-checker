# Laid-back Checker v0.1.2

Windows desktop toolkit for camping and backpacking.

## Included modules
- Weather Crosscheck: hourly forecast model comparison via Open-Meteo (ECMWF, NOAA GFS, DWD ICON).
- Gear Manager: local gear inventory, packed-weight total, and estimated packing volume from cylindrical or rectangular dimensions.
- Personal calibration records: checkbox-based selective deletion and full deletion, with recalculation after changes.
- Cold Simulator: conservative sleeping-system reference check (not a safety guarantee).
- Condensation Checker: dew-point-based condensation risk reference.
- Camp Restriction Map: offline South Korea map using 2025 Q2 SGIS administrative boundaries (252 sigungu features). All regions remain gray until legally verified camping-ban data is added.
- Settings: JSON data backup and restore; full local-data deletion also removes map annotations and saved gear sets.

## Local data and privacy
The app stores personal data in the operating system's application-data directory as `my_save.json`. It is not uploaded by the app. Weather requests send the selected place's latitude/longitude and forecast parameters to Open-Meteo. No account or API key is required for the free non-commercial service; follow Open-Meteo attribution and terms when distributing.

## Build on GitHub Actions
Push the project to the `main` branch or manually run **Build Windows EXE** from the Actions tab. Download the artifact named `Laid-back-Checker-Windows-v0.1.2` after the workflow succeeds.

## Limitations
The cold and condensation modules use simplified reference heuristics, not validated physiological or fabric-condensation models. Forecast model availability and coverage may vary. The restriction map uses SGIS administrative boundaries simplified by 100 m for display. Red is reserved for legally prohibited camping areas whose exact official spatial boundaries are verified (including applicable natural-park, water-source protection, public arboretum/garden, urban-park, and public-parking layers). The current package does not yet contain those verified prohibition polygons, so all regions remain gray. Excludes fire/cooking-only restrictions and trail/access closures.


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
- Map annotations use a semi-transparent red overlay so administrative boundaries remain visible.
- Personal calibration records can be selected and deleted independently of other saved data.
- The cold-simulator calculation engine is intentionally unchanged pending separate research.
