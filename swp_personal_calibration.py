"""SWP v1 personal calibration and CE v1 history reassessment.

The Ridge model estimates a user's *reported cold-feeling score* (0..4). It is
an empirical aid, not a physical heat-transfer model and never changes the core
SWP equipment/temperature verdict. CE v1 source records are copied and
reassessed; original records are not edited.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

import swp_v1_engine

FEATURE_SCHEMA = "swp_features_v1"
FEATURE_NAMES = (
    "comfort_margin_c",       # forecast minimum minus bag Comfort (deg C)
    "pad_r_value_us",         # manufacturer-facing US R-value; empirical predictor only
    "max_wind_gust_m_s",       # max of available mean wind / gust (m/s)
    "cold_sensitivity_index", # ordinal self-report 0..4
)
MIN_TRAINING_RECORDS = 20  # conservative product guardrail; not a validated statistical threshold
RIDGE_ALPHA = 1.0          # applied to standardized predictors; unpenalized intercept


@dataclass(frozen=True)
class RidgeModel:
    intercept: float
    coefficients: tuple[float, ...]
    means: tuple[float, ...]
    scales: tuple[float, ...]
    min_values: tuple[float, ...]
    max_values: tuple[float, ...]
    active_features: tuple[int, ...]
    feature_names: tuple[str, ...]
    sample_count: int
    alpha: float

    def predict(self, features: dict[str, float]) -> float:
        values = _validated_feature_vector(features)
        for i in range(len(self.feature_names)):
            if values[i] < self.min_values[i] - 1e-9 or values[i] > self.max_values[i] + 1e-9:
                raise ValueError(
                    f"'{self.feature_names[i]}' 값이 학습 기록 범위를 벗어나 개인 보정 추정을 표시하지 않습니다."
                )
        standardized = []
        for i in self.active_features:
            standardized.append((values[i] - self.means[i]) / self.scales[i])
        estimate = self.intercept + sum(c * x for c, x in zip(self.coefficients, standardized))
        return max(0.0, min(4.0, estimate))


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _parse_temp(spec: str, label: str) -> Optional[float]:
    match = re.search(rf"{label}\s*[:=]?\s*(-?\d+(?:\.\d+)?)", spec or "", re.I)
    return _finite_number(match.group(1)) if match else None


def _parse_pad_r(record: dict[str, Any]) -> Optional[float]:
    value = _finite_number(record.get("mat_r_value"))
    if value is not None:
        return value
    spec = str(record.get("mat_spec") or "")
    match = re.search(r"R[\s-]?value\s*[:=]?\s*(\d+(?:\.\d+)?)", spec, re.I)
    return _finite_number(match.group(1)) if match else None


def _sensitivity_index(value: Any) -> Optional[float]:
    number = _finite_number(value)
    if number is not None and 0 <= number <= 4 and number.is_integer():
        return number
    labels = {
        "안 탐": 0.0,
        "조금 탐": 1.0,
        "보통": 2.0,
        "많이 탐": 3.0,
        "엄청 탐": 4.0,
    }
    return labels.get(str(value or "").strip())


def _validated_feature_vector(features: dict[str, Any]) -> list[float]:
    if not isinstance(features, dict):
        raise ValueError("SWP v1 개인 보정 입력값이 올바르지 않습니다.")
    values = []
    for name in FEATURE_NAMES:
        number = _finite_number(features.get(name))
        if number is None:
            raise ValueError(f"개인 보정 입력값 '{name}'이 없거나 유효하지 않습니다.")
        values.append(number)
    if values[1] < 0 or values[2] < 0 or not 0 <= values[3] <= 4:
        raise ValueError("R-value·풍속·추위 민감도 범위를 확인해 주세요.")
    return values


def build_swp_features(record: dict[str, Any]) -> tuple[Optional[dict[str, float]], str]:
    """Build the SWP-specific empirical feature vector from a saved trip record."""
    if not isinstance(record, dict):
        return None, "기록 형식이 올바르지 않습니다."

    comfort = _finite_number(record.get("bag_comfort_c"))
    if comfort is None:
        comfort = _parse_temp(str(record.get("bag_spec") or ""), "comfort")
    minimum = _finite_number(record.get("min_temp_c"))
    pad_r = _parse_pad_r(record)
    wind = _finite_number(record.get("wind_m_s"))
    gust = _finite_number(record.get("gust_m_s"))
    sensitivity = _sensitivity_index(record.get("sensitivity"))

    missing = []
    if comfort is None:
        missing.append("침낭 Comfort")
    if minimum is None:
        missing.append("예상 최저기온")
    if pad_r is None:
        missing.append("매트 R-value")
    if wind is None and gust is None:
        missing.append("풍속")
    if sensitivity is None:
        missing.append("추위 민감도")
    if missing:
        return None, "개인 보정 입력 부족: " + ", ".join(missing)
    if pad_r < 0:
        return None, "매트 R-value가 음수입니다."
    if wind is not None and wind < 0 or gust is not None and gust < 0:
        return None, "풍속 값이 음수입니다."

    available_winds = [x for x in (wind, gust) if x is not None]
    features = {
        "comfort_margin_c": float(minimum - comfort),
        "pad_r_value_us": float(pad_r),
        "max_wind_gust_m_s": float(max(available_winds)),
        "cold_sensitivity_index": float(sensitivity),
    }
    try:
        _validated_feature_vector(features)
    except ValueError as exc:
        return None, str(exc)
    return features, "입력값 확인 완료"


def _solve_linear_system(matrix: list[list[float]], vector: list[float]) -> Optional[list[float]]:
    """Gaussian elimination with partial pivoting; returns None if singular."""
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


def fit_swp_ridge(
    records: list[dict[str, Any]],
    min_records: int = MIN_TRAINING_RECORDS,
    alpha: float = RIDGE_ALPHA,
) -> tuple[Optional[RidgeModel], str]:
    """Fit Ridge regression only on SWP v1 records and explicit post-trip ratings."""
    rows: list[tuple[list[float], float]] = []
    seen_migrations = set()
    for record in records or []:
        if not isinstance(record, dict) or record.get("prediction_model") != "swp_v1":
            continue
        reassessment = record.get("swp_reassessment")
        if isinstance(reassessment, dict) and reassessment.get("status") != "reassessed":
            continue
        if record.get("swp_calibration_eligible") is False:
            continue
        migration_id = record.get("swp_migration_id")
        if migration_id:
            if migration_id in seen_migrations:
                continue
            seen_migrations.add(migration_id)
        features = record.get(FEATURE_SCHEMA)
        if not isinstance(features, dict):
            features, _ = build_swp_features(record)
        target = _finite_number(record.get("observed_cold_rating"))
        if features is None or target is None or not 0 <= target <= 4:
            continue
        try:
            vector = _validated_feature_vector(features)
        except ValueError:
            continue
        rows.append((vector, float(target)))

    if len(rows) < min_records:
        return None, (
            f"SWP v1 개인 보정 기록 {len(rows)}개입니다. "
            f"현재 설정한 최소 {min_records}개에 도달하면 Ridge 보정을 계산합니다."
        )

    columns = list(zip(*(x for x, _ in rows)))
    means = [sum(col) / len(col) for col in columns]
    scales = [1.0] * len(FEATURE_NAMES)
    active = []
    for i, col in enumerate(columns):
        variance = sum((v - means[i]) ** 2 for v in col) / len(col)
        scale = math.sqrt(variance)
        if scale > 1e-9:
            active.append(i)
            scales[i] = scale
    if len(active) < 2:
        return None, "기록 조건의 변화가 부족합니다. 서로 다른 기온·매트·풍속 조건의 실제 기록이 더 필요합니다."
    targets = [y for _, y in rows]
    if max(targets) - min(targets) < 1e-9:
        return None, "실제 체감 추위 점수의 변화가 없어 Ridge 개인 보정식을 계산하지 않습니다."

    standardized_rows = []
    for vector, target in rows:
        standardized_rows.append(([(vector[i] - means[i]) / scales[i] for i in active], target))

    p = len(active) + 1  # intercept + active standardized features
    matrix = [[0.0] * p for _ in range(p)]
    rhs = [0.0] * p
    for x, y in standardized_rows:
        augmented = [1.0] + x
        for i in range(p):
            rhs[i] += augmented[i] * y
            for j in range(p):
                matrix[i][j] += augmented[i] * augmented[j]
    for i in range(1, p):  # do not penalize intercept
        matrix[i][i] += float(alpha)
    solved = _solve_linear_system(matrix, rhs)
    if solved is None:
        return None, "기록 조건이 불안정해 Ridge 보정식을 계산하지 못했습니다."

    model = RidgeModel(
        intercept=solved[0],
        coefficients=tuple(solved[1:]),
        means=tuple(means),
        scales=tuple(scales),
        min_values=tuple(min(col) for col in columns),
        max_values=tuple(max(col) for col in columns),
        active_features=tuple(active),
        feature_names=FEATURE_NAMES,
        sample_count=len(rows),
        alpha=float(alpha),
    )
    return model, (
        f"SWP v1 실제 체감 기록 {len(rows)}개로 Ridge 보정을 계산했습니다. "
        f"정규화 계수 α={alpha:g}을 적용했습니다. 추정값은 실제 체감 추위(0~4)의 참고치이며, 학습 데이터 범위 밖 조건에는 표시하지 않습니다."
    )


def reassess_ce_record(record: dict[str, Any], source_index: int) -> dict[str, Any]:
    """Create a SWP copy of a CE record; the source record is not changed."""
    source = copy.deepcopy(record)
    canonical = json.dumps(source, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))
    migration_id = hashlib.sha256(f"{source_index}:{canonical}".encode("utf-8")).hexdigest()[:20]
    converted = copy.deepcopy(source)
    converted.pop("features", None)  # CE feature vector is not an SWP feature vector.
    converted["legacy_features_snapshot"] = copy.deepcopy(source.get("features"))
    converted["prediction_model"] = "swp_v1"
    converted["prediction_model_label"] = "SWP v1 (CE v1 재평가)"
    converted["swp_migration_id"] = migration_id
    converted["migrated_from_model"] = "ce_v1"
    converted["source_prediction_model"] = source.get("prediction_model", "legacy")

    features, feature_note = build_swp_features(source)
    if features is not None:
        converted[FEATURE_SCHEMA] = features
    else:
        converted.pop(FEATURE_SCHEMA, None)

    comfort = _finite_number(source.get("bag_comfort_c"))
    if comfort is None:
        comfort = _parse_temp(str(source.get("bag_spec") or ""), "comfort")
    minimum = _finite_number(source.get("min_temp_c"))
    bag_spec = str(source.get("bag_spec") or "")
    limit = _finite_number(source.get("bag_limit_c"))
    if limit is None:
        limit = _parse_temp(bag_spec, "limit")
    extreme = _finite_number(source.get("bag_extreme_c"))
    if extreme is None:
        extreme = _parse_temp(bag_spec, "extreme")

    source_verdict = source.get("verdict")
    if minimum is None or comfort is None:
        status = "not_reevaluated"
        converted["source_verdict"] = source_verdict
        converted["verdict"] = "재평가 불가"
        reason = "SWP 재평가에 필요한 예상 최저기온 또는 침낭 Comfort 정보가 없습니다. 원본 판정은 CE v1 기록에 보존했습니다."
    else:
        try:
            result = swp_v1_engine.evaluate_swp_v1(
                ambient_min_c=minimum,
                comfort_c=comfort,
                limit_c=limit,
                extreme_c=extreme,
                pad_r_value=_parse_pad_r(source),
                wind_m_s=_finite_number(source.get("wind_m_s")),
                gust_m_s=_finite_number(source.get("gust_m_s")),
                humidity_pct=_finite_number(source.get("humidity_pct")),
                precipitation=source.get("precipitation"),
                ground=source.get("ground"),
                shelter=source.get("shelter"),
                ventilation=source.get("ventilation"),
                sensitivity_index=_sensitivity_index(source.get("sensitivity")),
            )
            converted["source_verdict"] = source_verdict
            converted["verdict"] = result.verdict
            converted["swp_base_verdict"] = result.base_verdict
            converted["swp_reassessment"] = {
                "status": "reassessed",
                "reason": "과거 입력값을 현재 SWP v1 규칙으로 별도 재평가했습니다.",
                "source_verdict": source_verdict,
                "pad_status": result.pad_status,
                "warnings": list(result.warnings),
                "engine_model_id": swp_v1_engine.MODEL_ID,
            }
            status = "reassessed"
            reason = feature_note
        except (TypeError, ValueError, OverflowError) as exc:
            status = "not_reevaluated"
            converted["source_verdict"] = source_verdict
            converted["verdict"] = "재평가 불가"
            reason = f"과거 입력값을 SWP v1 규칙으로 재평가하지 못했습니다: {exc}"

    converted["swp_reassessment"] = converted.get("swp_reassessment") or {
        "status": status,
        "reason": reason,
        "source_verdict": source_verdict,
        "engine_model_id": swp_v1_engine.MODEL_ID,
    }

    target = _finite_number(source.get("observed_cold_rating"))
    eligible = bool(features is not None and target is not None and 0 <= target <= 4 and status == "reassessed")
    converted["swp_calibration_eligible"] = eligible
    converted["swp_calibration_note"] = (
        "재평가된 SWP v1 데이터와 실제 체감 점수가 있어 개인 보정 후보입니다."
        if eligible else
        (feature_note if features is None else "실제 캠핑 후 체감 추위(0~4) 기록이 없어 개인 보정 학습 대상이 아닙니다.")
    )
    converted["model_note"] = "CE v1 원본 기록을 보존한 별도 SWP v1 재평가 기록입니다. 기존 CE 판정은 변경되지 않았습니다."
    converted["saved_at"] = source.get("saved_at") or datetime.now().isoformat(timespec="minutes")
    return converted


def migrate_ce_records_to_swp(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Append SWP reassessment copies for CE/legacy records exactly once."""
    output = list(records or [])
    known_ids = {
        str(r.get("swp_migration_id"))
        for r in output if isinstance(r, dict) and r.get("swp_migration_id")
    }
    created = 0
    eligible = 0
    reassessed = 0
    duplicate_occurrences: dict[str, int] = {}
    for index, record in enumerate(list(output)):
        if not isinstance(record, dict):
            continue
        model = record.get("prediction_model", "legacy")
        if model not in (None, "", "legacy", "ce_v1"):
            continue
        canonical = json.dumps(record, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))
        fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        occurrence = duplicate_occurrences.get(fingerprint, 0)
        duplicate_occurrences[fingerprint] = occurrence + 1
        converted = reassess_ce_record(record, occurrence)
        migration_id = converted["swp_migration_id"]
        if migration_id in known_ids:
            continue
        known_ids.add(migration_id)
        output.append(converted)
        created += 1
        if converted.get("swp_reassessment", {}).get("status") == "reassessed":
            reassessed += 1
        if converted.get("swp_calibration_eligible"):
            eligible += 1
    return output, {"created": created, "reassessed": reassessed, "eligible": eligible}
