# Laid-back Checker Android — UI foundation

Android-native Compose starter, visually aligned with the Windows desktop app: deep charcoal, warm cream, muted olive, restrained borders, and minimal outdoor-tool styling.

## Responsive behavior
- Compact phones: single-column form with vertical scrolling.
- Expanded windows (600dp+): two-column input layout.
- Uses dp/sp and system status/navigation bars; no fixed pixel dimensions.
- Result page remains a vertical information hierarchy.

## Current implementation status
- Implemented: Android project skeleton, Compose theme, adaptive input layout, equipment/environment/personal input controls, result-page shell.
- Not yet implemented: SWP v2.5 Kotlin engine port, PC-vs-Android parity tests, persistent records, gear inventory import, hourly weather-profile handoff, release signing and APK validation.
- The result page is intentionally marked as a preview. It does not fabricate a suitability verdict or thermal margin.

## Open in Android Studio
Open this folder as a Gradle project. Use JDK 17 and Android SDK 35. Gradle plugin versions are pinned in the root build file. Build/run after Android Studio completes Gradle sync.

## Engine port reference
`reference/swp_v25_engine.py` and `reference/swp_v2_engine.py` are the exact source snapshots used as the porting reference. Keep their model behavior and limitations intact; do not replace missing calculations with UI-side heuristics.
