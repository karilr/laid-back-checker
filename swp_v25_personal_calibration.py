"""SWP v2.5 personal calibration.

Uses seven cumulative Ridge regressions for an ordinal 1..8 cold-experience
scale. The outputs are ranked category estimates, not calibrated probabilities.
This module never changes SWP v2.5's equipment/suitability verdict.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Optional


FEATURE_SCHEMA = "swp_features_v25"
LEGACY_FEATURE_SCHEMAS = ("swp_features_v2",)  # read-only compatibility for early v2.5 records
FEATURE_NAMES = (
    "comfort_margin_c",       # forecast minimum minus bag Comfort (°C)
    "average_temperature_margin_c", # average nighttime temperature minus Comfort
    "pad_r_value_us",         # manufacturer-facing US R-value
    "wind_mean_m_s",          # mean wind speed
    "wind_gust_m_s",          # gust speed; kept separate from mean wind
    "humidity_pct",           # relative humidity; empirical predictor, not a penalty
    "cold_sensitivity_index", # self-report 0..4
)
MIN_TRAINING_RECORDS = 30  # conservative product gate; not a validated sufficiency threshold
RIDGE_ALPHA = 2.0

EXPERIENCE_LABELS = {
    1: "따뜻하고 편안하게 잠 (추위를 거의 느끼지 않음)",
    2: "보통 (특별히 춥거나 덥지 않음)",
    3: "약간 서늘했음 (수면 방해는 거의 없음)",
    4: "으슬으슬했음 (추위를 느끼지만 계속 잠)",
    5: "추워서 잠에서 깸 (추위로 잠이 깸)",
    6: "많이 추웠음 (반복해서 깨거나 뒤척임)",
    7: "너무 추웠음 (정상적인 수면이 어려움)",
    8: "추위로 수면·야영 중단 (추위 때문에 중단)",
}


@dataclass(frozen=True)
class ThresholdRidge:
    intercept: float
    coefficients: tuple[float, ...]
    constant_score: Optional[float] = None


@dataclass(frozen=True)
class OrdinalRidgeModel:
    thresholds: tuple[ThresholdRidge, ...]
    means: tuple[float, ...]
    scales: tuple[float, ...]
    min_values: tuple[float, ...]
    max_values: tuple[float, ...]
    active_features: tuple[int, ...]
    sample_count: int
    unique_ratings: tuple[int, ...]
    alpha: float

    def predict_level(self, features: dict[str, float]) -> int:
        values = _validated_feature_vector(features)
        for i, name in enumerate(FEATURE_NAMES):
            if values[i] < self.min_values[i] - 1e-9 or values[i] > self.max_values[i] + 1e-9:
                raise ValueError(f"'{name}' 값이 학습 기록 범위를 벗어나 개인 추정 단계를 표시하지 않습니다.")
        standardized = [(values[i] - self.means[i]) / self.scales[i] for i in self.active_features]
        cumulative = []
        for model in self.thresholds:
            if model.constant_score is not None:
                score = model.constant_score
            else:
                score = model.intercept + sum(c * x for c, x in zip(model.coefficients, standardized))
            cumulative.append(max(0.0, min(1.0, score)))
        cumulative = _isotonic_non_decreasing(cumulative)
        class_scores = [cumulative[0]]
        class_scores.extend(cumulative[i] - cumulative[i - 1] for i in range(1, 7))
        class_scores.append(1.0 - cumulative[-1])
        class_scores = [max(0.0, x) for x in class_scores]
        # These are model scores derived from Ridge fits, not calibrated probabilities.
        best = max(range(8), key=lambda idx: (class_scores[idx], -idx))
        return best + 1


def _finite(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _parse_temp(spec: str, label: str) -> Optional[float]:
    match = re.search(rf"{label}\s*[:=]?\s*(-?\d+(?:\.\d+)?)", spec or "", re.I)
    return _finite(match.group(1)) if match else None


def _parse_pad_r(record: dict[str, Any]) -> Optional[float]:
    value = _finite(record.get("mat_r_value"))
    if value is not None:
        return value
    spec = str(record.get("mat_spec") or "")
    match = re.search(r"R[\s-]?value\s*[:=]?\s*(\d+(?:\.\d+)?)", spec, re.I)
    return _finite(match.group(1)) if match else None


def _sensitivity_index(value: Any) -> Optional[float]:
    number = _finite(value)
    if number is not None and 0 <= number <= 4 and number.is_integer():
        return number
    labels = {"안 탐": 0.0, "조금 탐": 1.0, "보통": 2.0, "많이 탐": 3.0, "엄청 탐": 4.0}
    return labels.get(str(value or "").strip())


def _validated_feature_vector(features: dict[str, Any]) -> list[float]:
    if not isinstance(features, dict):
        raise ValueError("SWP v2.5 개인 보정 입력값이 올바르지 않습니다.")
    values = []
    for name in FEATURE_NAMES:
        number = _finite(features.get(name))
        if number is None:
            raise ValueError(f"개인 보정 입력값 '{name}'이 없거나 유효하지 않습니다.")
        values.append(number)
    if values[2] < 0 or values[3] < 0 or values[4] < 0 or not 0 <= values[5] <= 100 or not 0 <= values[6] <= 4:
        raise ValueError("R-value·풍속·습도·추위 민감도 범위를 확인해 주세요.")
    return values


def build_swp_v25_features(record: dict[str, Any]) -> tuple[Optional[dict[str, float]], str]:
    if not isinstance(record, dict):
        return None, "기록 형식이 올바르지 않습니다."
    comfort = _finite(record.get("bag_comfort_c"))
    if comfort is None:
        comfort = _parse_temp(str(record.get("bag_spec") or ""), "comfort")
    minimum = _finite(record.get("min_temp_c"))
    average = _finite(record.get("avg_temp_c"))
    pad = _parse_pad_r(record)
    wind = _finite(record.get("wind_m_s"))
    gust = _finite(record.get("gust_m_s"))
    humidity = _finite(record.get("humidity_pct"))
    sensitivity = _sensitivity_index(record.get("sensitivity"))
    missing = []
    for label, value in (("침낭 Comfort", comfort), ("예상 최저기온", minimum), ("야간 평균기온", average), ("매트 R-value", pad),
                         ("평균 풍속", wind), ("돌풍", gust), ("습도", humidity), ("추위 민감도", sensitivity)):
        if value is None:
            missing.append(label)
    if missing:
        return None, "개인 보정 입력 부족: " + ", ".join(missing)
    features = {
        "comfort_margin_c": float(minimum - comfort),
        "average_temperature_margin_c": float(average - comfort),
        "pad_r_value_us": float(pad),
        "wind_mean_m_s": float(wind),
        "wind_gust_m_s": float(gust),
        "humidity_pct": float(humidity),
        "cold_sensitivity_index": float(sensitivity),
    }
    try:
        _validated_feature_vector(features)
    except ValueError as exc:
        return None, str(exc)
    return features, "입력값 확인 완료"


def _solve_linear_system(matrix: list[list[float]], vector: list[float]) -> Optional[list[float]]:
    a = [row[:] for row in matrix]
    b = vector[:]
    n = len(b)
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(a[row][col]))
        if abs(a[pivot][col]) < 1e-12:
            return None
        a[col], a[pivot] = a[pivot], a[col]
        b[col], b[pivot] = b[pivot], b[col]
        divisor = a[col][col]
        for j in range(col, n):
            a[col][j] /= divisor
        b[col] /= divisor
        for row in range(n):
            if row == col:
                continue
            factor = a[row][col]
            if factor == 0:
                continue
            for j in range(col, n):
                a[row][j] -= factor * a[col][j]
            b[row] -= factor * b[col]
    return b


def _isotonic_non_decreasing(values: list[float]) -> list[float]:
    """Pool-adjacent-violators projection for cumulative ordinal scores."""
    blocks: list[list[float]] = []  # [mean, weight]
    for value in values:
        blocks.append([float(value), 1.0])
        while len(blocks) >= 2 and blocks[-2][0] > blocks[-1][0]:
            right = blocks.pop()
            left = blocks.pop()
            weight = left[1] + right[1]
            mean = (left[0] * left[1] + right[0] * right[1]) / weight
            blocks.append([mean, weight])
    result: list[float] = []
    for mean, weight in blocks:
        result.extend([max(0.0, min(1.0, mean))] * int(weight))
    return result


def _fit_binary_ridge(x_rows: list[list[float]], y_rows: list[float], alpha: float) -> Optional[ThresholdRidge]:
    if not y_rows:
        return None
    if min(y_rows) == max(y_rows):
        return ThresholdRidge(0.0, tuple(), float(sum(y_rows) / len(y_rows)))
    p = len(x_rows[0]) + 1
    matrix = [[0.0] * p for _ in range(p)]
    rhs = [0.0] * p
    for x, y in zip(x_rows, y_rows):
        augmented = [1.0] + x
        for i in range(p):
            rhs[i] += augmented[i] * y
            for j in range(p):
                matrix[i][j] += augmented[i] * augmented[j]
    for i in range(1, p):
        matrix[i][i] += alpha
    solved = _solve_linear_system(matrix, rhs)
    if solved is None:
        return None
    return ThresholdRidge(solved[0], tuple(solved[1:]), None)


def _record_features(record: dict[str, Any]) -> Optional[dict[str, Any]]:
    features = record.get(FEATURE_SCHEMA)
    if isinstance(features, dict):
        return features
    # Early v0.3.x builds used this key for genuine SWP v2.5 records.
    for legacy_key in LEGACY_FEATURE_SCHEMAS:
        legacy_features = record.get(legacy_key)
        if isinstance(legacy_features, dict):
            return legacy_features
    features, _ = build_swp_v25_features(record)
    return features


def fit_swp_v25_ordinal_ridge(
    records: list[dict[str, Any]],
    min_records: int = MIN_TRAINING_RECORDS,
    alpha: float = RIDGE_ALPHA,
) -> tuple[Optional[OrdinalRidgeModel], str]:
    rows: list[tuple[list[float], int]] = []
    for record in records or []:
        if not isinstance(record, dict) or record.get("prediction_model") != "swp_v25":
            continue
        if record.get("swp_v25_calibration_eligible") is False:
            continue
        features = _record_features(record)
        target = _finite(record.get("observed_cold_experience_v25"))
        if features is None or target is None or not target.is_integer() or not 1 <= target <= 8:
            continue
        try:
            vector = _validated_feature_vector(features)
        except ValueError:
            continue
        rows.append((vector, int(target)))

    count = len(rows)
    if count < min_records:
        return None, f"SWP v2.5 적격 개인 기록 {count}개입니다. 현재 설정한 최소 {min_records}개에 도달하면 순서형 Ridge 보정을 계산합니다."
    ratings = sorted({y for _, y in rows})
    if len(ratings) < 3:
        return None, "실제 체감 단계가 3종류 이상 관측되어야 개인 경향을 구분할 수 있습니다."

    columns = list(zip(*(x for x, _ in rows)))
    means = [sum(col) / count for col in columns]
    scales = []
    active = []
    for idx, col in enumerate(columns):
        variance = sum((value - means[idx]) ** 2 for value in col) / count
        scale = math.sqrt(variance)
        scales.append(scale if scale > 1e-9 else 1.0)
        if scale > 1e-9:
            active.append(idx)
    if len(active) < 3:
        return None, "기록 조건의 다양성이 부족합니다. 서로 다른 기온·매트·바람 조건이 더 필요합니다."

    standardized_rows = [[(vector[i] - means[i]) / scales[i] for i in active] for vector, _ in rows]
    threshold_models = []
    for threshold in range(1, 8):
        targets = [1.0 if rating <= threshold else 0.0 for _, rating in rows]
        threshold_model = _fit_binary_ridge(standardized_rows, targets, float(alpha))
        if threshold_model is None:
            return None, "기록 조건이 불안정해 순서형 Ridge 모델을 계산하지 못했습니다."
        threshold_models.append(threshold_model)

    model = OrdinalRidgeModel(
        thresholds=tuple(threshold_models), means=tuple(means), scales=tuple(scales),
        min_values=tuple(min(col) for col in columns), max_values=tuple(max(col) for col in columns),
        active_features=tuple(active), sample_count=count, unique_ratings=tuple(ratings), alpha=float(alpha),
    )
    return model, (
        f"실제 야영 체감 기록 {count}개와 {len(ratings)}종류의 체감 단계로 순서형 Ridge 개인 보정을 계산했습니다. "
        "학습 범위 밖 조건에는 추정 단계를 표시하지 않습니다. 이 모델은 사용자 경험의 통계적 참고치이며 "
        "SWP v2.5 기본 적합도·경고를 변경하지 않습니다."
    )

def progress_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    v25_records = [r for r in (records or []) if isinstance(r, dict) and r.get("prediction_model") == "swp_v25"]
    eligible: list[tuple[list[float], dict[str, Any]]] = []
    for record in v25_records:
        rating = _finite(record.get("observed_cold_experience_v25"))
        features = _record_features(record)
        if rating is None or not rating.is_integer() or not 1 <= rating <= 8:
            continue
        if record.get("swp_v25_calibration_eligible") is False or features is None:
            continue
        try:
            vector = _validated_feature_vector(features)
        except ValueError:
            continue
        eligible.append((vector, record))

    count = len(eligible)
    unique = len({int(_finite(record.get("observed_cold_experience_v25"))) for _, record in eligible})
    active_features = 0
    if eligible:
        columns = list(zip(*(vector for vector, _ in eligible)))
        active_features = sum(
            1 for col in columns
            if math.sqrt(sum((value - sum(col) / len(col)) ** 2 for value in col) / len(col)) > 1e-9
        )

    if count < 10:
        stage, next_target = "기록 축적 중", 10
    elif count < 20:
        stage, next_target = "개인 보정 준비 중", 20
    elif count < MIN_TRAINING_RECORDS:
        stage, next_target = "초기 학습 데이터 축적 중", MIN_TRAINING_RECORDS
    elif unique < 3:
        stage, next_target = "체감 단계 다양성 부족", None
    elif active_features < 3:
        stage, next_target = "조건 다양성 부족", None
    elif count < 50:
        stage, next_target = "초기 개인 보정 계산 가능", 50
    elif count < 100:
        stage, next_target = "개인 경향 분석 중", 100
    else:
        stage, next_target = "장기 개인 기록 확보", None
    return {
        "eligible_count": count,
        "total_v25_records": len(v25_records),
        "unique_rating_count": unique,
        "active_feature_count": active_features,
        "stage": stage,
        "next_target": next_target,
        "minimum": MIN_TRAINING_RECORDS,
        "progress_ratio": min(1.0, count / MIN_TRAINING_RECORDS),
        "note": (
            "기록 개수와 진행 막대는 앱의 초기 운영 기준이며 예측 정확도나 통계적 충분성을 보장하지 않습니다. "
            "다양한 추위 단계와 기온·매트·바람 조건도 함께 필요합니다."
        ),
    }
