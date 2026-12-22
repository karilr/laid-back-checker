# Laid-back Checker v0.2.1

## Model policy
- SWP v2 remains the only model for new cold-weather assessments.
- CE v1 is retained as a read-only historical reference. New CE v1 assessments are disabled.
- CE v1 historical results and calibration data remain preserved and separate from SWP v2.
- Existing CE v1 and SWP v1 records may be copied into separately reassessed SWP v2 records; source rows are not overwritten.

## Repository
- Includes full application source, assets, model engines, calibration modules, tests and GitHub Actions workflow.
- Adds `.gitignore` and `GITHUB_UPLOAD.md` for repository upload.
