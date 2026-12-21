"""SWP v1 — Severe Cold Weather Prediction Model.

Beta rule-based assessment module for Laid-back Checker.
This is a practical, provisional reference model, not a medical or safety predictor.

Design:
- Keep ISO sleeping-bag temperature bands as the first assessment layer.
- Assess the sleeping pad independently; do not convert R-value into degrees Celsius.
- Apply one provisional downgrade when the commonly published camping-pad R-value
  (US/ASTM-style product label) is below 4.0. This is an explicitly provisional
  beta guardrail, not a universal winter-safety threshold. The input assumes the
  common manufacturer-facing US/ASTM-style R-value number, not RSI.
- Treat wind, wetness, shelter, and sensitivity as warnings until calibrated data
  supports defensible numerical penalties.
- Never mix SWP beta records into the legacy model's personal calibration.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


MODEL_ID = "swp_v1"
MODEL_NAME = "SWP v1"
MODEL_FULL_NAME = "Severe Cold Weather Prediction Model"
MODEL_STATUS = "BETA"

# Provisional operating guardrail using the common manufacturer-facing camping
# pad R-value scale. It is not a certified universal threshold.
PAD_R_GUARDRAIL_US = 4.0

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
    beta_note: str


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


def evaluate_swp_v1(
    ambient_min_c: float,
    comfort_c: float,
    limit_c: Optional[float] = None,
    extreme_c: Optional[float] = None,
    pad_r_value: Optional[float] = None,
    wind_m_s: float = 0.0,
    gust_m_s: float = 0.0,
    humidity_pct: Optional[float] = None,
    precipitation: str = "없음",
    ground: str = "건조",
    shelter: str = "일반",
    ventilation: str = "보통",
    sensitivity_index: int = 2,
) -> SWPAssessment:
    """Return the SWP v1 beta verdict and transparent contributing factors.

    `pad_r_value` is interpreted as the common manufacturer-facing camping-pad
    R-value (US/ASTM-style scale). Do not pass an RSI value without converting it.
    """
    ambient_min_c = float(ambient_min_c)
    comfort_c = float(comfort_c)
    margin = comfort_margin(ambient_min_c, comfort_c)

    base_verdict, bag_summary = _bag_verdict(
        ambient_min_c, comfort_c, limit_c, extreme_c
    )
    verdict = base_verdict
    warnings: list[str] = []

    # Independent pad gate: no conversion from R-value to °C.
    pad_downgraded = False
    pad_value: Optional[float]
    if pad_r_value is None:
        pad_value = None
        pad_status = "미평가"
        warnings.append(
            "매트 R-value가 없어 지면 단열 상태를 평가하지 못했습니다. SWP v1에서는 이 항목을 임의의 온도 페널티로 바꾸지 않습니다."
        )
    else:
        pad_value = float(pad_r_value)
        if pad_value < 0:
            raise ValueError("매트 R-value는 음수일 수 없습니다.")
        if pad_value < PAD_R_GUARDRAIL_US:
            pad_status = "베타 기준 미달"
            old_rank = _VERDICT_RANK[verdict]
            new_rank = min(3, old_rank + 1)
            verdict = next(k for k, v in _VERDICT_RANK.items() if v == new_rank)
            pad_downgraded = new_rank > old_rank
            warnings.append(
                f"매트 R-value {pad_value:g}가 SWP v1 임시 참고선 {PAD_R_GUARDRAIL_US:g}보다 낮습니다. 지면 단열 부족 가능성을 반영해 판정을 한 단계 보수적으로 조정했습니다."
                if pad_downgraded else
                f"매트 R-value {pad_value:g}가 SWP v1 임시 참고선 {PAD_R_GUARDRAIL_US:g}보다 낮습니다. 이미 부적합 판정이므로 추가 하향은 하지 않았습니다."
            )
        else:
            pad_status = "베타 참고선 이상"
            warnings.append(
                f"매트 R-value {pad_value:g}는 SWP v1 임시 참고선 {PAD_R_GUARDRAIL_US:g} 이상입니다. 실제 단열 적합성을 보장하는 기준은 아닙니다."
            )

    # Environmental factors are shown as caution flags, not fabricated °C penalties.
    if shelter == "바람 노출":
        warnings.append("바람에 직접 노출되는 설영 환경입니다. 실제 외풍과 장비 흔들림을 확인하세요.")
    if float(wind_m_s) >= 8.0 or float(gust_m_s) >= 15.0:
        warnings.append("강한 바람 또는 돌풍이 예상됩니다. 텐트 차폐와 고정 상태를 확인하세요.")
    if precipitation not in ("", "없음", None):
        warnings.append(f"{precipitation} 예보가 있습니다. 침낭과 의류가 젖지 않도록 방수·보호 대책을 마련하세요.")
    if ground in ("습윤", "적설", "결빙"):
        warnings.append(f"지면 상태가 '{ground}'입니다. 바닥 습기·냉기와 매트 설치 상태를 확인하세요.")
    if ventilation == "환기 불량":
        warnings.append("환기가 부족하면 결로와 습기 축적 가능성이 커집니다.")
    if humidity_pct is not None and float(humidity_pct) >= 85:
        warnings.append("상대습도가 높습니다. 결로와 장비 습윤 가능성을 확인하세요.")
    if int(sensitivity_index) >= 3:
        warnings.append("추위 민감도가 높은 편으로 입력되었습니다. 개인 체감 차이를 고려해 보수적으로 준비하세요.")

    summary = (
        f"침낭 Comfort 여유 {margin:+.1f}℃를 기준으로 1차 평가한 뒤, "
        "매트 단열 상태를 별도 제한조건으로 확인하고 환경 위험은 경고로 표시합니다."
    )
    beta_note = (
        f"SWP v1 베타 임시 규칙: 제조사 제품 표기(US/ASTM식) R-value가 {PAD_R_GUARDRAIL_US:g} 미만이면 한 단계 보수적으로 조정합니다. "
        "R-value를 ℃로 환산하지 않으며, 이 기준은 현장 데이터로 검증된 보편적 안전 기준이 아닙니다. "
        "바람·강수·습기·개인 민감도는 검증된 환산계수가 없어 경고로만 표시합니다."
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
        beta_note=beta_note,
    )
