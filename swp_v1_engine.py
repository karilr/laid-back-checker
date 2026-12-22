"""SWP v1 — Severe Cold Weather Prediction Model.

Rule-based assessment module for Laid-back Checker.

Design:
- Keep ISO sleeping-bag temperature bands as the first assessment layer.
- Assess the sleeping pad independently; do not convert R-value into degrees Celsius.
- Use manufacturer-facing US/ASTM-style camping-pad R-value numbers for the v1
  baseline classification:
    * R < 4.0: below the winter baseline; apply one conservative rating step.
    * 4.0 <= R < 5.5: winter baseline.
    * R >= 5.5: extreme-cold recommended baseline.
- These are SWP v1 equipment-assessment baselines, not universal safety guarantees.
- Treat wind, wetness, shelter, and sensitivity as warnings until calibrated data
  supports defensible numerical penalties.
- Keep SWP v1 personal-calibration records separate from CE v1 records.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


MODEL_ID = "swp_v1"
MODEL_NAME = "SWP v1"
MODEL_FULL_NAME = "Severe Cold Weather Prediction Model"
MODEL_STATUS = "CURRENT"

# Manufacturer-facing camping-pad R-value scale (US/ASTM-style number).
PAD_WINTER_BASELINE_US = 4.0
PAD_EXTREME_COLD_RECOMMENDED_US = 5.5
# Backward-compatible alias for any existing UI integrations.
PAD_R_GUARDRAIL_US = PAD_WINTER_BASELINE_US

_VERDICT_RANK = {
    "매우 편안": 0,
    "적합": 1,
    "주의 필요": 2,
    "부적합": 3,
}


@dataclass(frozen=True)
class SWPAssessment:
    verdict: str
    base_verdict: str
    comfort_margin_c: float
    pad_r_value: Optional[float]
    pad_status: str
    pad_downgraded: bool
    warnings: tuple[str, ...]
    summary: str
    model_note: str


def comfort_margin(ambient_min_c: float, comfort_c: float) -> float:
    """Positive means the forecast minimum is warmer than the bag Comfort rating."""
    return float(ambient_min_c) - float(comfort_c)


def _bag_verdict(
    ambient_min_c: float,
    comfort_c: float,
    limit_c: Optional[float],
    extreme_c: Optional[float],
) -> tuple[str, str]:
    if extreme_c is not None and ambient_min_c <= float(extreme_c):
        return (
            "부적합",
            "예상 최저기온이 침낭 Extreme 등급 이하입니다. 극한 온도 영역이므로 사용을 권장하지 않습니다."
        )

    margin = comfort_margin(ambient_min_c, comfort_c)
    if margin >= 5.0:
        return (
            "매우 편안",
            "예상 최저기온이 침낭 Comfort 기준보다 5℃ 이상 높습니다. 침낭 등급상 여유가 있는 조건입니다."
        )
    if margin >= 0:
        return (
            "적합",
            "예상 최저기온이 침낭 Comfort 기준과 같거나 더 높습니다. 실제 체감은 매트·의류·환경과 개인차에 따라 달라집니다."
        )
    if limit_c is not None and ambient_min_c >= float(limit_c):
        return (
            "주의 필요",
            "예상 최저기온이 Comfort보다 낮지만 Limit 이상입니다. Limit는 편안한 수면을 보장하는 온도가 아닙니다."
        )
    return (
        "부적합",
        "예상 최저기온이 침낭 Limit보다 낮거나 Limit 정보가 없습니다. 더 따뜻한 장비와 대체 계획을 검토하세요."
    )


def classify_pad_r_value(pad_r_value: Optional[float]) -> tuple[str, bool, str]:
    """Classify manufacturer US/ASTM-style pad R-value against SWP v1 baselines.

    Returns (status, below_baseline, explanation). No R-to-temperature conversion
    is performed.
    """
    if pad_r_value is None:
        return (
            "미평가",
            False,
            "매트 R-value가 없어 단열 상태를 평가하지 못했습니다. 제품 표기 수치를 입력하면 기준선을 확인할 수 있습니다."
        )

    import math
    value = float(pad_r_value)
    if not math.isfinite(value):
        raise ValueError("매트 R-value는 유한한 숫자여야 합니다.")
    if value < 0:
        raise ValueError("매트 R-value는 음수일 수 없습니다.")

    if value < PAD_WINTER_BASELINE_US:
        return (
            "기준선 미달",
            True,
            f"매트 R-value {value:g}: SWP v1 동계 기본선 R{PAD_WINTER_BASELINE_US:.1f} 미만입니다. 추가 단열을 고려하세요."
        )
    if value < PAD_EXTREME_COLD_RECOMMENDED_US:
        return (
            "동계 기본선 충족",
            False,
            f"매트 R-value {value:g}: 동계 기본선 R{PAD_WINTER_BASELINE_US:.1f}을 충족합니다. 혹한기 권장선은 R{PAD_EXTREME_COLD_RECOMMENDED_US:.1f} 이상입니다."
        )
    return (
        "혹한기 권장선 충족",
        False,
        f"매트 R-value {value:g}: SWP v1 혹한기 권장선 R{PAD_EXTREME_COLD_RECOMMENDED_US:.1f} 이상입니다. 전체 수면 시스템의 적합성을 보장하지는 않습니다."
    )


def evaluate_swp_v1(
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
) -> SWPAssessment:
    """Return the SWP v1 verdict and transparent contributing factors.

    `pad_r_value` must be the common manufacturer-facing US/ASTM-style R-value.
    Do not pass an RSI value without converting it to the product-label scale.
    """
    import math

    def finite_required(name, value):
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f"{name} 값이 올바르지 않습니다.")
        if not math.isfinite(number):
            raise ValueError(f"{name} 값은 유한한 숫자여야 합니다.")
        return number

    ambient_min_c = finite_required("예상 최저기온", ambient_min_c)
    comfort_c = finite_required("침낭 Comfort", comfort_c)
    if limit_c is not None:
        limit_c = finite_required("침낭 Limit", limit_c)
        if comfort_c < limit_c:
            raise ValueError("침낭 온도 등급 순서는 Comfort ≥ Limit ≥ Extreme이어야 합니다.")
    if extreme_c is not None:
        extreme_c = finite_required("침낭 Extreme", extreme_c)
        if limit_c is not None and limit_c < extreme_c:
            raise ValueError("침낭 온도 등급 순서는 Comfort ≥ Limit ≥ Extreme이어야 합니다.")
        if limit_c is None and comfort_c < extreme_c:
            raise ValueError("침낭 온도 등급 순서를 확인해 주세요.")
    margin = comfort_margin(ambient_min_c, comfort_c)

    base_verdict, _bag_summary = _bag_verdict(
        ambient_min_c, comfort_c, limit_c, extreme_c
    )
    verdict = base_verdict
    warnings: list[str] = []

    pad_value = None if pad_r_value is None else finite_required("매트 R-value", pad_r_value)
    pad_status, pad_below_baseline, pad_message = classify_pad_r_value(pad_value)
    pad_downgraded = False
    warnings.append(pad_message)

    # Below R4.0, apply one conservative category step. R4.0–5.4 and R5.5+
    # are labels for equipment readiness; do not invent a °C conversion.
    if pad_below_baseline:
        old_rank = _VERDICT_RANK[verdict]
        new_rank = min(3, old_rank + 1)
        verdict = next(k for k, v in _VERDICT_RANK.items() if v == new_rank)
        pad_downgraded = new_rank > old_rank
        if pad_downgraded:
            warnings.append("매트가 SWP v1 동계 기본선에 미달하여 종합 판정을 한 단계 보수적으로 조정했습니다.")
        else:
            warnings.append("매트가 동계 기본선에 미달합니다. 기본 판정이 이미 부적합이어서 추가 하향은 하지 않았습니다.")

    # Environmental factors are shown as caution flags, not fabricated °C penalties.
    if shelter == "바람 노출":
        warnings.append("바람에 직접 노출되는 설영 환경입니다. 실제 외풍과 장비 흔들림을 확인하세요.")
    wind_value = None if wind_m_s is None else finite_required("평균 풍속", wind_m_s)
    gust_value = None if gust_m_s is None else finite_required("돌풍", gust_m_s)
    humidity_value = None if humidity_pct is None else finite_required("습도", humidity_pct)
    if (wind_value is not None and wind_value < 0) or (gust_value is not None and gust_value < 0):
        raise ValueError("풍속은 음수일 수 없습니다.")
    if humidity_value is not None and not 0 <= humidity_value <= 100:
        raise ValueError("습도는 0~100 범위여야 합니다.")
    if (wind_value is not None and wind_value >= 8.0) or (gust_value is not None and gust_value >= 15.0):
        warnings.append("강한 바람 또는 돌풍이 예상됩니다. 텐트 차폐와 고정 상태를 확인하세요.")
    if precipitation not in ("", "없음", None):
        warnings.append(f"{precipitation} 예보가 있습니다. 침낭과 의류가 젖지 않도록 방수·보호 대책을 마련하세요.")
    if ground in ("습윤", "적설", "결빙"):
        warnings.append(f"지면 상태가 '{ground}'입니다. 바닥 습기·냉기와 매트 설치 상태를 확인하세요.")
    if ventilation == "환기 불량":
        warnings.append("환기가 부족하면 결로와 습기 축적 가능성이 커집니다.")
    if humidity_value is not None and humidity_value >= 85:
        warnings.append("상대습도가 높습니다. 결로와 장비 습윤 가능성을 확인하세요.")
    if sensitivity_index is not None and int(sensitivity_index) >= 3:
        warnings.append("추위 민감도가 높은 편으로 입력되었습니다. 개인 체감 차이를 고려해 보수적으로 준비하세요.")

    summary = (
        f"침낭 Comfort 여유 {margin:+.1f}℃를 기준으로 1차 평가한 뒤, "
        "매트의 SWP v1 기준선 충족 여부를 별도로 확인하고 환경 위험은 경고로 표시합니다."
    )
    model_note = (
        f"SWP v1 매트 기준선(제조사 US/ASTM식 R-value): "
        f"R{PAD_WINTER_BASELINE_US:g} 미만은 기준선 미달, "
        f"R{PAD_WINTER_BASELINE_US:g}~{PAD_EXTREME_COLD_RECOMMENDED_US - 0.1:.1f}는 동계 기본선, "
        f"R{PAD_EXTREME_COLD_RECOMMENDED_US:g} 이상은 혹한기 권장선입니다. "
        "R-value를 ℃로 환산하지 않으며, 이 기준은 장비 평가용 참고 기준이지 안전 보증이 아닙니다. "
        "바람·강수·습기·환기·개인 민감도는 검증된 환산계수가 없어 경고로만 표시합니다."
    )

    return SWPAssessment(
        verdict=verdict,
        base_verdict=base_verdict,
        comfort_margin_c=margin,
        pad_r_value=pad_value,
        pad_status=pad_status,
        pad_downgraded=pad_downgraded,
        warnings=tuple(warnings),
        summary=summary,
        model_note=model_note,
    )
