# Python 설치 없이 Windows EXE 사용하기

이 프로젝트는 GitHub Actions의 Windows 빌드 서버에서 EXE를 만듭니다.
사용자 PC에는 Python을 설치할 필요가 없습니다.

## 기존 저장소에 업데이트하기

1. 기존 `laid-back-checker` 저장소를 엽니다.
2. `Code` → `Add file` → `Upload files`를 선택합니다.
3. 이 ZIP의 프로젝트 파일을 압축 해제한 뒤, 파일과 폴더를 저장소 루트에 업로드합니다.
4. 기존 파일과 같은 경로에는 새 파일을 덮어씁니다.
5. `Commit changes`를 누릅니다.

`main` 브랜치에 반영되면 Windows EXE 빌드가 자동으로 시작됩니다.
수동 실행은 `Actions` → `Build Windows EXE` → `Run workflow`에서도 가능합니다.

## EXE 다운로드

1. 저장소의 `Actions` 탭을 엽니다.
2. 가장 최근 `Build Windows EXE` 실행을 선택합니다.
3. 작업이 초록색 체크로 끝났는지 확인합니다.
4. 실행 기록 아래 `Artifacts`에서 `Laid-back-Checker-Windows-v0.3.1`를 다운로드합니다.
5. ZIP 압축을 풀고 `Laid-back Checker.exe`를 실행합니다.

## 참고

- v0.3.1은 날씨 교차분석 화면 복구, 시간별 예보의 SWP v2.5 전달, 상세 환경 입력 스크롤 개선, 지도 화면 초기화 오류 진단을 포함합니다. SWP v2.5 통합 평가와 오프라인 야영 제한 지도도 유지됩니다.

- EXE는 Windows용입니다.
- Windows SmartScreen 경고가 나타날 수 있습니다. 현재 배포본은 코드 서명 인증서로 서명되지 않았습니다.
- 지도 배경은 압축된 오프라인 PNG를 사용하고, 개인 표시는 별도 로컬 파일에 저장합니다.
- 앱은 처음 여는 기능 화면만 생성하므로 시작 시 불필요한 화면과 지도 데이터를 미리 적재하지 않습니다.
- SWP v2.5가 신규 분석의 유일한 모델이며, CE v1과 SWP v1은 이전 기록 열람·비교용으로만 유지됩니다. SWP v1 실행 엔진은 제거되었으며, 과거 기록은 SWP v2가 별도로 재평가합니다. CE v1 신규 분석은 비활성화되어 있습니다. 과거 기록은 원본을 보존한 채 별도의 SWP v2 보존용 재평가 기록으로 복사됩니다. 과거 0~4 체감 점수는 새 1~8 척도로 자동 변환하지 않습니다.
