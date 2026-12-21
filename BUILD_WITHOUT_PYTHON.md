# Python 설치 없이 Windows EXE 만들기

이 프로젝트에는 GitHub Actions 자동 빌드 설정이 포함되어 있습니다.
GitHub의 Windows 빌드 서버가 Python과 필요한 패키지를 설치하고 EXE를 만듭니다.
사용자 PC에는 Python을 설치할 필요가 없습니다.

## 한 번만 해야 하는 설정
1. https://github.com 에 로그인하거나 무료 계정을 만듭니다.
2. 새 Repository를 만듭니다. 예: laid-back-checker
3. 이 ZIP의 `laid_back_checker` 폴더 안 파일과 `.github` 폴더를 저장소에 업로드합니다.
   - GitHub 웹에서 `Add file` → `Upload files`를 사용하면 됩니다.
   - `.github/workflows/build-windows.yml` 경로가 그대로 유지되어야 합니다.
4. 업로드가 끝나면 저장소의 `Actions` 탭을 엽니다.
5. `Build Windows EXE` 작업을 선택하고 `Run workflow`를 누릅니다.
6. 작업이 초록색 체크로 끝나면 실행 기록 아래 `Artifacts`에서
   `Laid-back-Checker-Windows-v0.1.2`을 다운로드합니다.
7. ZIP을 풀고 `Laid-back Checker.exe`를 실행합니다.

## 참고
- 이 방식은 GitHub 계정과 저장소 업로드가 필요합니다.
- GitHub Actions의 사용량/제한은 계정 종류와 현재 정책에 따릅니다.
- EXE는 Windows용으로 빌드됩니다. macOS/Linux용이 아닙니다.
- 현재 결과물은 홈 화면과 메뉴 골격만 구현한 초기 버전입니다.
  다섯 기능의 실제 동작은 아직 추가되지 않았습니다.
- 개인 장비 데이터 저장, 날씨 API, 지도 데이터는 아직 연결되지 않았습니다.
