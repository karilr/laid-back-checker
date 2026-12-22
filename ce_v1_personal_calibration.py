"""Personal cold-feeling calibration for CE v1 (Legacy).

Uses only CE v1 / legacy records and the original 0..4 experience scale.
The estimate is advisory and never changes the CE v1 equipment verdict.
"""
from __future__ import annotations

import math
from typing import Any, Optional

MIN_TRAINING_RECORDS = 8
RIDGE_ALPHA = 0.25
FEATURE_NAMES = ("d_t", "d_r", "b_n", "sensitivity")


def _finite(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def build_features(
    *, comfort_c: float, minimum_c: float, pad_r_value: Optional[float],
    height_cm: float, weight_kg: float, sensitivity_index: int,
) -> list[float]:
    comfort = _finite(comfort_c)
    minimum = _finite(minimum_c)
    height = _finite(height_cm)
    weight = _finite(weight_kg)
    sensitivity = _finite(sensitivity_index)
    pad_r = _finite(pad_r_value)
    if any(value is None for value in (comfort, minimum, height, weight, sensitivity)):
        raise ValueError("CE v1 개인 보정 입력값이 부족합니다.")
    if not 100 <= height <= 230 or not 30 <= weight <= 250:
        raise ValueError("신장 또는 체중 입력 범위를 확인해 주세요.")
    if not 0 <= sensitivity <= 4 or not sensitivity.is_integer():
        raise ValueError("추위 민감도는 0~4 범위여야 합니다.")
    if pad_r is not None and pad_r < 0:
        raise ValueError("매트 R-value는 음수일 수 없습니다.")

    # Original CE feature definitions retained for compatibility with older records.
    d_t = max(0.0, comfort - minimum) / 10.0
    d_r = max(0.0, (4.0 - pad_r) / 4.0) if pad_r is not None else 0.0
    area = 0.02350 * (height ** 0.42246) * (weight ** 0.51456)
    b_n = (area / weight) / ((0.02350 * (170.0 ** 0.42246) * (70.0 ** 0.51456)) / 70.0) - 1.0
    return [float(d_t), float(d_r), float(b_n), float(sensitivity)]


def eligible_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    eligible = []
    for record in records or []:
        if not isinstance(record, dict):
            continue
        model = record.get("prediction_model", "legacy")
        # Older CE records either used 'legacy' or had no prediction_model key.
        if model not in (None, "", "legacy", "ce_v1"):
            continue
        features = record.get("features")
        target = _finite(record.get("observed_cold_rating"))
        if not isinstance(features, list) or len(features) != 4 or target is None or not 0 <= target <= 4:
            continue
        vector = [_finite(value) for value in features]
        if any(value is None for value in vector):
            continue
        eligible.append({"features": [float(value) for value in vector], "target": float(target)})
    return eligible


def _solve(matrix: list[list[float]], vector: list[float]) -> Optional[list[float]]:
    a = [row[:] for row in matrix]
    b = vector[:]
    size = len(b)
    for col in range(size):
        pivot = max(range(col, size), key=lambda row: abs(a[row][col]))
        if abs(a[pivot][col]) < 1e-10:
            return None
        a[col], a[pivot] = a[pivot], a[col]
        b[col], b[pivot] = b[pivot], b[col]
        divisor = a[col][col]
        for j in range(col, size):
            a[col][j] /= divisor
        b[col] /= divisor
        for row in range(size):
            if row == col:
                continue
            factor = a[row][col]
            for j in range(col, size):
                a[row][j] -= factor * a[col][j]
            b[row] -= factor * b[col]
    return b


def fit_ridge(records: list[dict[str, Any]], min_records: int = MIN_TRAINING_RECORDS):
    rows = eligible_records(records)
    if len(rows) < min_records:
        return None, f"CE v1 실제 체감 기록 {len(rows)}개입니다. 개인 보정은 최소 {min_records}개부터 표시합니다."
    features = [row["features"] for row in rows]
    targets = [row["target"] for row in rows]
    if any(max(row[i] for row in features) - min(row[i] for row in features) < 1e-8 for i in range(4)):
        return None, "기록의 입력 조건 변화가 부족합니다. 서로 다른 기온·매트·신체·민감도 조건의 실제 기록이 더 필요합니다."
    if max(targets) - min(targets) < 1e-8:
        return None, "실제 체감 점수의 변화가 없어 CE v1 개인 보정식을 계산하지 않습니다."

    size = 5  # intercept + 4 feature coefficients
    matrix = [[0.0] * size for _ in range(size)]
    rhs = [0.0] * size
    for x, y in zip(features, targets):
        augmented = [1.0] + x
        for i in range(size):
            rhs[i] += augmented[i] * y
            for j in range(size):
                matrix[i][j] += augmented[i] * augmented[j]
    for i in range(1, size):
        matrix[i][i] += RIDGE_ALPHA
    coefficients = _solve(matrix, rhs)
    if coefficients is None:
        return None, "기록 조건이 충분히 다양하지 않아 CE v1 개인 보정식을 계산하지 못했습니다."
    return coefficients, f"CE v1 실제 체감 기록 {len(rows)}개로 Ridge 개인 보정식을 계산했습니다. 정규화 0.25 적용."


def predict(coefficients: list[float], features: list[float]) -> float:
    if len(coefficients) != 5 or len(features) != 4:
        raise ValueError("CE v1 개인 보정 모델 형식이 올바르지 않습니다.")
    estimate = coefficients[0] + sum(coefficients[index + 1] * value for index, value in enumerate(features))
    return max(0.0, min(4.0, float(estimate)))


def progress_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    rows = eligible_records(records)
    ratings = {int(row["target"]) for row in rows}
    return {
        "eligible_count": len(rows),
        "minimum": MIN_TRAINING_RECORDS,
        "unique_rating_count": len(ratings),
        "note": (
            f"체감 점수 종류 {len(ratings)}/5. CE v1 보정은 CE v1 및 과거 Legacy 기록만 사용하며 "
            "SWP v2.5 기록과 섞지 않습니다."
        ),
    }
