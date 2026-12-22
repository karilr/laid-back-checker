"""CE v1 (Legacy) cold-weather equipment assessment.

This is the original basic cold-weather model that preceded SWP and was later
renamed CE v1. It remains available as an optional evaluator; SWP v2.5 stays
the default. CE v1 uses the original sleeping-bag temperature-boundary rules
and reports environment conditions as warnings rather than fabricated scores.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any, Optional

MODEL_ID = "ce_v1"
MODEL_NAME = "CE v1"
MODEL_FULL_NAME = "Legacy Cold-weather Evaluation v1"


@dataclass(frozen=True)
class CEAssessment:
    verdict: str
    explanation: str
    minimum_temperature_c: float
    comfort_c: float
    limit_c: Optional[float]
    extreme_c: Optional[float]
    comfort_margin_c: float
    warnings: tuple[str, ...]
    model_note: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _finite(name: str, value: Any, *, required: bool = False) -> Optional[float]:
    if value is None and not required:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{name} 값이 올바르지 않습니다.")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        if required:
            raise ValueError(f"{name} 값이 올바르지 않습니다.")
        return None
    if not math.isfinite(result):
        raise ValueError(f"{name} 값은 유한한 숫자여야 합니다.")
    return result


def evaluate_ce_v1(
    *,
    ambient_min_c: float,
    comfort_c: float,
    limit_c: Optional[float] = None,
    extreme_c: Optional[float] = None,
    sensitivity_index: int = 2,
    ground: str = "건조",
    shelter: str = "일반",
    wind_m_s: Optional[float] = None,
    gust_m_s: Optional[float] = None,
    precipitation: str = "없음",
    ventilation: str = "보통",
) -> CEAssessment:
    """Evaluate with the legacy CE v1 temperature thresholds.

    CE v1 does not incorporate pad R-value, anthropometry or time-integrated
    weather diagnostics into its verdict. They may be shown as context elsewhere.
    """
    minimum = _finite("예상 최저기온", ambient_min_c, required=True)
    comfort = _finite("침낭 Comfort", comfort_c, required=True)
    limit = _finite("침낭 Limit", limit_c)
    extreme = _finite("침낭 Extreme", extreme_c)
    wind = _finite("평균 풍속", wind_m_s)
    gust_value = _finite("돌풍", gust_m_s)

    if limit is not None and comfort < limit:
        raise ValueError("침낭 온도 등급 순서는 Comfort ≥ Limit ≥ Extreme이어야 합니다.")
    if extreme is not None:
        if limit is not None and limit < extreme:
            raise ValueError("침낭 온도 등급 순서는 Comfort ≥ Limit ≥ Extreme이어야 합니다.")
        if limit is None and comfort < extreme:
            raise ValueError("침낭 온도 등급 순서를 확인해 주세요.")
    if wind is not None and wind < 0 or gust_value is not None and gust_value < 0:
        raise ValueError("풍속은 음수일 수 없습니다.")
    try:
        sensitivity = int(sensitivity_index)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("추위 민감도 입력값이 올바르지 않습니다.")
    if not 0 <= sensitivity <= 4:
        raise ValueError("추위 민감도는 0~4 범위여야 합니다.")

    margin = minimum - comfort
    if extreme is not None and minimum <= extreme:
        verdict = "부적합"
        explanation = (
            "예상 최저 기온이 침낭 Extreme 등급 이하입니다. 이 조건에서 사용을 권장하지 않습니다. "
            "더 안전한 보온 장비와 실내 대피 계획을 마련하세요."
        )
    elif margin >= 5.0:
        verdict = "매우 편안"
        explanation = (
            "예상 최저 기온이 침낭 Comfort 기준보다 5°C 이상 높습니다. "
            "침낭 온도 등급상 여유가 있는 조건이지만 실제 수면의 편안함을 보장하지는 않습니다."
        )
    elif margin >= 0:
        verdict = "적합"
        explanation = (
            f"예상 최저 기온({minimum:g}°C)이 침낭 Comfort({comfort:g}°C)와 같거나 더 높습니다. "
            "Comfort와 정확히 같은 온도도 '적합'으로 표시합니다. "
            "개인차와 매트·의류·바람·습도에 따라 체감은 달라집니다."
        )
    elif limit is not None and minimum >= limit:
        verdict = "주의 필요"
        explanation = (
            "예상 최저 기온이 Comfort보다 낮지만 Limit 이상입니다. "
            "Limit는 편안한 수면 기준이 아니므로 보온 여유를 확보하고 대체 대피 계획을 준비하세요."
        )
    else:
        verdict = "부적합"
        explanation = (
            "예상 최저 기온이 입력한 Limit보다 낮거나 Limit 정보가 없습니다. "
            "현재 장비 조합은 권장하기 어렵습니다. 더 따뜻한 장비와 대체 대피 계획을 마련하세요."
        )

    warnings: list[str] = []
    if sensitivity >= 3:
        warnings.append("추위 민감도 높음")
    if ground in ("습윤", "적설", "결빙"):
        warnings.append("습윤·눈·얼음 지면은 단열 저하 가능")
    if shelter == "바람 노출" or (wind is not None and wind >= 8) or (gust_value is not None and gust_value >= 15):
        warnings.append("바람 노출 및 텐트 열손실 가능")
    if precipitation not in (None, "", "없음"):
        warnings.append("강수·적설로 인한 젖음 위험")
    if ventilation == "환기 불량":
        warnings.append("환기 불량: 쉘터 내부 공기 흐름과 환기구 상태를 확인")

    return CEAssessment(
        verdict=verdict,
        explanation=explanation,
        minimum_temperature_c=minimum,
        comfort_c=comfort,
        limit_c=limit,
        extreme_c=extreme,
        comfort_margin_c=margin,
        warnings=tuple(warnings),
        model_note=(
            "CE v1은 기존 기본 혹한기 모델의 판정 방식을 유지합니다. 최저기온과 침낭 Comfort·Limit·Extreme "
            "등급을 비교하며, 매트 R-value·체형·환경 요소는 최종 등급에 임의 가중하지 않고 별도 참고·주의 정보로 다룹니다."
        ),
    )
