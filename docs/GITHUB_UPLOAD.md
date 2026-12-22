# GitHub 저장소 업로드 안내

이 프로젝트는 Laid-back Checker v0.3.2 전체 소스입니다. ZIP을 푼 뒤 프로젝트 폴더의 **내용 전체**를 GitHub 저장소 루트에 업로드하세요. 숨김 폴더 `.github/workflows/`도 포함되어야 자동 Windows 빌드가 작동합니다.

## Git으로 업로드

프로젝트 폴더에서 실행합니다.

```bash
git init
git add .
git commit -m "Laid-back Checker v0.3.2 - SWP v2.5"
git branch -M main
git remote add origin https://github.com/사용자명/저장소명.git
git push -u origin main
```

이미 저장소가 있다면 `git init`과 `git remote add origin`은 기존 설정에 따라 생략하거나 확인하세요.

## GitHub 웹에서 업로드

1. GitHub에서 기존 저장소를 엽니다.
2. 프로젝트 폴더 안의 파일·폴더 전체를 저장소에 반영합니다.
3. `.github` 숨김 폴더, `assets`, `tests`, `docs` 폴더가 빠지지 않았는지 확인합니다.
4. Commit changes를 누릅니다.

## Windows EXE

`main` 브랜치에 push하거나 Actions 탭에서 **Build Windows EXE**를 실행합니다. 빌드 성공 후 `Laid-back-Checker-Windows-v0.3.2` 아티팩트를 다운로드합니다.

## 주의

- `my_save.json` 및 백업 파일은 개인 데이터이므로 업로드하지 마세요.
- 신규 분석은 SWP v2.5가 기본이며, 기존 모델 CE v1도 모델 선택 영역에서 선택해 사용할 수 있습니다.
- SWP v1·SWP v2 실행 엔진은 포함하지 않습니다. 모델별 개인 보정과 기상·텐트·지도 모듈은 별도 기능으로 유지됩니다.
- 기존 Legacy 기록은 CE v1 기록으로 인식되며, CE v1과 SWP v2.5의 기록·개인 보정은 서로 섞이지 않습니다.
