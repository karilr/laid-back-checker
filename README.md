# Laid-back Checker v0.1

## 현재 포함된 기능
- Windows 데스크톱 앱 기본 창
- 다크 미니멀 테마와 산 능선 벡터 배경
- 마우스 오버 시 확장되는 사이드바
- 5개 핵심 모듈의 화면 진입 구조

아직 모듈 계산/지도/API 기능은 연결되지 않은 UI 골격입니다.

## 실행
1. Python 3.11 이상 설치
2. 터미널에서 프로젝트 폴더로 이동
3. `py -m venv .venv`
4. `.venv\\Scripts\\activate`
5. `pip install -r requirements.txt`
6. `python main.py`

## EXE 빌드 (Windows)
`pip install pyinstaller`
`pyinstaller --noconfirm --onefile --windowed --name "Laid-back Checker" main.py`

개인 데이터 저장 기능은 다음 단계에서 `my_save.json`으로 연결할 예정입니다.
