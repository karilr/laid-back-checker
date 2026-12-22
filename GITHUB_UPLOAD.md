# GitHub 저장소 업로드 안내

이 압축 파일은 Laid-back Checker v0.3.1의 전체 소스 저장소입니다. 압축을 푼 뒤 `laid-back-checker-main` 폴더의 **내용 전체**를 GitHub 저장소 루트에 올리세요. `.github/workflows/build-windows.yml`도 포함되어 있어야 자동 Windows 빌드가 작동합니다.

## Git으로 업로드(권장)

프로젝트 폴더에서 아래 명령을 실행합니다.

```bash
git init
git add .
git commit -m "Release Laid-back Checker v0.3.1 - SWP v2.5"
git branch -M main
git remote add origin https://github.com/사용자명/저장소명.git
git push -u origin main
```

이미 GitHub 저장소가 있다면 `git init`과 `git remote add origin`은 기존 설정 여부에 따라 생략하거나 확인하세요.

## GitHub 웹에서 업로드

1. GitHub에서 저장소를 만들거나 기존 저장소를 엽니다.
2. 압축을 푼 `laid-back-checker-main` 폴더 안의 파일·폴더를 저장소 루트에 업로드합니다.
3. 숨김 폴더인 `.github`가 반드시 포함됐는지 확인합니다. 웹 업로드에서 숨김 폴더가 누락되면 Actions 빌드가 실행되지 않습니다.
4. 커밋합니다.

## Windows EXE 빌드

`main` 브랜치에 push하면 GitHub Actions의 `Build Windows EXE`가 자동 실행됩니다. 또는 저장소의 Actions 탭에서 수동 실행할 수 있습니다. 빌드 성공 후 `Laid-back-Checker-Windows-v0.3.1` 아티팩트를 받으면 됩니다.

## 유의사항

- `my_save.json`과 백업 파일은 사용자 개인 기록이므로 저장소에 올리지 마세요. `.gitignore`에 제외 규칙이 포함되어 있습니다.
- `assets/`, `korea_map_data.py`, 엔진 모듈, 테스트 및 `.github/workflows/`를 삭제하지 마세요.
- CE v1은 신규 분석이 비활성화된 읽기 전용 과거 모델입니다. 과거 CE 기록은 원본으로 보존하고, SWP v2 보존용 재평가 복사본 및 개인 보정 데이터와 섞지 않습니다.
