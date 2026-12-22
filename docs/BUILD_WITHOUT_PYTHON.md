# Python 설치 없이 Windows EXE 사용하기

Windows EXE는 GitHub Actions 빌드 서버에서 생성됩니다. 사용자 PC에는 Python을 설치할 필요가 없습니다.

## 기존 저장소 업데이트

1. 기존 `laid-back-checker` GitHub 저장소를 엽니다.
2. ZIP의 프로젝트 폴더 안에 있는 파일과 폴더를 저장소 루트에 반영합니다.
3. 기존 파일과 같은 경로에는 새 파일을 덮어씁니다. `.github/workflows/build-windows.yml`과 `assets/`, `tests/`, `docs/`도 포함해야 합니다.
4. 변경사항을 commit/push 합니다.

`main` 브랜치에 push하면 Windows EXE 빌드가 자동으로 시작됩니다. 수동 실행은 `Actions` → `Build Windows EXE` → `Run workflow`에서 할 수 있습니다.

## EXE 다운로드

1. 저장소의 `Actions` 탭을 엽니다.
2. 가장 최근 `Build Windows EXE` 실행을 선택합니다.
3. 빌드가 초록색 체크로 끝났는지 확인합니다.
4. `Laid-back-Checker-Windows-v0.3.2` 아티팩트를 다운로드합니다.
5. 아티팩트 ZIP을 풀고 `Laid-back Checker.exe`를 실행합니다.

## 참고

- EXE는 Windows 전용입니다.
- 코드 서명 인증서가 없으면 Windows SmartScreen 경고가 나타날 수 있습니다.
- 사용자 개인 데이터 `my_save.json`과 백업 파일은 GitHub 저장소에 올리지 마세요. `.gitignore`가 이를 제외합니다.
- 신규 분석 모델은 SWP v2.5와 CE v1을 선택할 수 있습니다. SWP v2.5가 기본값이며 CE v1은 기존 기본 혹한기 판정 방식으로 신규 분석에도 사용할 수 있습니다.
- `swp_v25_engine.py`와 `ce_v1_engine.py`는 각각 해당 모델의 평가 로직입니다. SWP v1·SWP v2의 별도 실행 엔진은 포함하지 않습니다.
- 개인 보정은 `swp_v25_personal_calibration.py`와 `ce_v1_personal_calibration.py`에서 모델별로 분리 관리합니다.
- 별도 결로 예측이나 위험등급은 제공하지 않습니다. 실측 실내 온습도가 있으면 이슬점만 계산합니다.
