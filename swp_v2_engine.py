"""SWP v2 — multi-constraint cold-weather sleep suitability assessment.

This module classifies equipment/environment constraints. It is not a body-
temperature, hypothermia-onset, or safety predictor.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Optional

MODEL_ID = "swp_v2"
MODEL_NAME = "SWP v2"
MODEL_FULL_NAME = "Severe Cold Weather Prediction Model"

PAD_WINTER_BASELINE_US = 4.0
PAD_EXTREME_COLD_RECOMMENDED_US = 5.5

LEVEL_LABELS = {
    1: "여유 있음",
    2: "적합",
    3: "주의 필요",
    4: "위험",
    5: "부적합",
}
LEVEL_DESCRIPTIONS = {
    1: "입력된 조건에서 주요 제한 요소가 확인되지 않았습니다. 안전을 보장하는 뜻은 아닙니다.",
    2: "기본 조건은 충족하지만 추가로 확인할 사항이 있습니다.",
    3: "침낭 또는 매트의 여유가 부족하거나 환경 주의사항이 있습니다.",
    4: "침낭 Limit 경계 아래의 조건입니다. 장비 또는 야영 계획을 변경하는 편이 좋습니다.",
    5: "침낭 Extreme 경계 이하의 조건입니다. 현재 계획으로 진행하지 마세요.",
}


@dataclass(frozen=True)
class SWPAssessment:
    overall_level: int
    verdict: str
    description: str
    bag_status: str
    comfort_margin_c: float
    limit_margin_c: Optional[float]
    extreme_margin_c: Optional[float]
    pad_r_value: Optional[float]
    pad_status: str
    pad_limited: bool
    warnings: tuple[str, ...]
    confidence: str
    confidence_note: str
    summary: str
    model_note: str


def _finite(name: str, value: object, required: bool = False) -> Optional[float]:
    if value is None and not required:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{name} 값이 올바르지 않습니다.")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        if required:
            raise ValueError(f"{name} 값이 올바르지 않습니다.")
        return None
    if not math.isfinite(number):
        raise ValueError(f"{name} 값은 유한한 숫자여야 합니다.")
    return number


def classify_pad_r_value(value: Optional[float]) -> tuple[str, bool]:
    """Classify a manufacturer-facing US R-value; no temperature conversion."""
    if value is None:
        return "미평가", False
    number = _finite("매트 R-value", value, True)
    if number < 0:
        raise ValueError("매트 R-value는 음수일 수 없습니다.")
    if number < PAD_WINTER_BASELINE_US:
        return "동계 기본선 미달", True
    if number < PAD_EXTREME_COLD_RECOMMENDED_US:
        return "동계 기본선", False
    return "혹한기 여유 범주", False


def evaluate_swp_v2(
    ambient_min_c: float,
    comfort_c: float,
    limit_c: Optional[float] = None,
    extreme_c: Optional[float] = None,
    pad_r_value: Optional[float] = None,
    wind_m_s: Optional[float] = None,
    gust_m_s: Optional[float] = None,
    humidity_pct: Optional[float] = None,
    precipitation: str = "없음",
    ground: str = "건조",
    shelter: str = "일반",
    ventilation: str = "보통",
    sensitivity_index: Optional[int] = None,
    user_height_cm: Optional[float] = None,
    user_weight_kg: Optional[float] = None,
    bag_user_height_max_cm: Optional[float] = None,
) -> SWPAssessment:
    """Evaluate the weakest known constraint and report confidence separately.

    The five-level result is an operational product classification, not a
    validated probability or a medical/safety prediction. Environmental flags
    are not converted into invented temperature penalties.
    """
    minimum = _finite("예상 최저기온", ambient_min_c, True)
    comfort = _finite("침낭 Comfort", comfort_c, True)
    limit = _finite("침낭 Limit", limit_c)
    extreme = _finite("침낭 Extreme", extreme_c)
    pad = _finite("매트 R-value", pad_r_value)
    wind = _finite("평균 풍속", wind_m_s)
    gust = _finite("돌풍", gust_m_s)
    humidity = _finite("상대습도", humidity_pct)
    height = _finite("사용자 신장", user_height_cm)
    weight = _finite("사용자 체중", user_weight_kg)
    height_max = _finite("침낭 권장 최대 신장", bag_user_height_max_cm)

    if limit is not None and comfort < limit:
        raise ValueError("침낭 온도 등급 순서는 Comfort ≥ Limit ≥ Extreme이어야 합니다.")
    if extreme is not None:
        if limit is not None and limit < extreme:
            raise ValueError("침낭 온도 등급 순서는 Comfort ≥ Limit ≥ Extreme이어야 합니다.")
        if limit is None and comfort < extreme:
            raise ValueError("침낭 온도 등급 순서를 확인해 주세요.")
    if pad is not None and pad < 0:
        raise ValueError("매트 R-value는 음수일 수 없습니다.")
    if wind is not None and wind < 0 or gust is not None and gust < 0:
        raise ValueError("풍속은 음수일 수 없습니다.")
    if humidity is not None and not 0 <= humidity <= 100:
        raise ValueError("상대습도는 0~100 범위여야 합니다.")
    if height is not None and not 100 <= height <= 230:
        raise ValueError("사용자 신장은 100~230cm 범위여야 합니다.")
    if weight is not None and not 30 <= weight <= 250:
        raise ValueError("사용자 체중은 30~250kg 범위여야 합니다.")
    if height_max is not None and height_max <= 0:
        raise ValueError("침낭 권장 최대 신장은 양수여야 합니다.")

    comfort_margin = minimum - comfort
    limit_margin = minimum - limit if limit is not None else None
    extreme_margin = minimum - extreme if extreme is not None else None
    pad_status, pad_limited = classify_pad_r_value(pad)

    # Start from the sleeping-bag temperature band.
    if extreme is not None and minimum <= extreme:
        bag_status = "극한 위험 경계 이하"
        level = 5
    elif limit is not None and minimum <= limit:
        bag_status = "Limit 경계 이하"
        level = 4
    elif minimum < comfort:
        bag_status = "Comfort 기준 미달"
        level = 3
    elif minimum == comfort:
        bag_status = "Comfort 경계"
        level = 2
    else:
        bag_status = "Comfort 범위"
        level = 2

    warnings: list[str] = []
    if pad is None:
        warnings.append("매트 R-value가 없어 지면 단열 상태를 확인하지 못했습니다.")
        level = max(level, 3)
    elif pad_limited:
        warnings.append(
            f"매트 R{pad:g}은 SWP v2 동계 기본선 R{PAD_WINTER_BASELINE_US:.1f} 미만입니다. 추가 단열을 검토하세요."
        )
        level = max(level, 3)

    if limit is None:
        warnings.append("침낭 Limit 정보가 없어 낮은 온도 구간을 완전히 평가할 수 없습니다.")
    if extreme is None:
        warnings.append("침낭 Extreme 정보가 없어 극한 경계 판정이 제한됩니다.")

    # Human dimensions are captured. Height is only used when the product has
    # an explicit structured maximum-user-height specification. Weight is
    # retained as context; no unsupported cold-resistance coefficient is used.
    if height is not None and height_max is not None and height > height_max:
        warnings.append(
            f"사용자 신장 {height:g}cm가 침낭의 권장 최대 신장 {height_max:g}cm를 초과합니다. 핏과 압박 여부를 확인하세요."
        )
        level = max(level, 3)

    # Environmental conditions remain explicit caution flags. They are not
    # converted into °C penalties. Any caution prevents the top '여유 있음'
    # label, but does not silently rewrite temperature bands.
    if shelter == "바람 노출":
        warnings.append("바람에 직접 노출되는 설영 환경입니다. 실제 외풍과 쉘터 고정 상태를 확인하세요.")
    if precipitation not in (None, "", "없음"):
        warnings.append(f"{precipitation} 예보가 있습니다. 침낭·의류의 습윤을 방지하세요.")
    if ground in ("습윤", "적설", "결빙"):
        warnings.append(f"지면 상태가 '{ground}'입니다. 바닥 습기와 매트 설치 상태를 확인하세요.")
    if ventilation == "환기 불량":
        warnings.append("환기가 부족한 환경입니다. 쉘터 내부 공기 흐름과 환기구 상태를 확인하세요.")
    if sensitivity_index is not None:
        try:
            sensitivity = int(sensitivity_index)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("추위 민감도 입력값이 올바르지 않습니다.")
        if not 0 <= sensitivity <= 4:
            raise ValueError("추위 민감도는 0~4 범위여야 합니다.")
        if sensitivity >= 3:
            warnings.append("추위 민감도가 높은 편으로 입력되었습니다. 개인 경험에 맞춰 보수적으로 준비하세요.")
    if warnings and level == 1:
        level = 2

    # Top band requires a fully specified bag boundary and a strong pad class.
    # It remains a product label, not a guarantee of safe or comfortable sleep.
    if (
        minimum > comfort
        and limit is not None
        and extreme is not None
        and pad is not None
        and pad >= PAD_EXTREME_COLD_RECOMMENDED_US
        and not warnings
    ):
        level = 1

    confidence_missing = []
    if limit is None:
        confidence_missing.append("Limit");
    if extreme is None:
        confidence_missing.append("Extreme")
    if pad is None:
        confidence_missing.append("매트 R-value")
    if wind is None:
        confidence_missing.append("평균 풍속")
    if humidity is None:
        confidence_missing.append("습도")
    if confidence_missing:
        confidence = "낮음" if (limit is None or extreme is None or pad is None) else "보통"
        confidence_note = "확인되지 않은 입력: " + ", ".join(confidence_missing)
    else:
        confidence = "높음"
        confidence_note = "핵심 장비 등급과 주요 환경 입력이 확인되었습니다. 실제 현장 상태까지 보증하지는 않습니다."

    verdict = LEVEL_LABELS[level]
    summary = LEVEL_DESCRIPTIONS[level]
    model_note = (
        "침낭 온도 등급, 매트 R-value, 환경 경고를 별도 평가하는 다중 제한요소 모델입니다. "
        "R-value는 ℃로 환산하지 않으며, 환경 변수에는 근거 없는 고정 온도 페널티를 적용하지 않습니다. "
        "평가는 입력된 장비·예보 조건에 대한 참고 분류이며 실제 체온·저체온증·야영 안전을 예측하거나 보증하지 않습니다."
    )
    return SWPAssessment(
        overall_level=level,
        verdict=verdict,
        description=summary,
        bag_status=bag_status,
        comfort_margin_c=comfort_margin,
        limit_margin_c=limit_margin,
        extreme_margin_c=extreme_margin,
        pad_r_value=pad,
        pad_status=pad_status,
        pad_limited=pad_limited,
        warnings=tuple(warnings),
        confidence=confidence,
        confidence_note=confidence_note,
        summary=summary,
        model_note=model_note,
    )
