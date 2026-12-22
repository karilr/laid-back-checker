"""SWP v2.5 hybrid cold-weather sleep assessment.

The engine combines manufacturer temperature boundaries and pad ratings with
nightly weather-profile diagnostics, body-size context and explicit moisture
condition warnings. It deliberately does NOT predict condensation, convert ISO
bag ratings to R-values, convert pad R-values to temperatures, or predict core
temperature/hypothermia.

Time-integrated cold exposure is reported in degree-hours below bag Comfort; it
is a transparent exposure descriptor, not a calibrated physiological heat-loss
or safety metric. External convection h is diagnostic only.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
import math
from typing import Any, Iterable, Optional

import swp_v2_engine
from tent_metadata import parse_rated_capacity

MODEL_ID = "swp_v25"
MODEL_NAME = "SWP v2.5"
MODEL_FULL_NAME = "Severe Cold Weather Prediction Model v2.5"


@dataclass(frozen=True)
class NightProfileSummary:
    point_count: int
    covered_hours: float
    min_temperature_c: float
    mean_temperature_c: float
    max_temperature_c: float
    hours_below_comfort: float
    degree_hours_below_comfort_c_h: float
    hours_below_limit: Optional[float]
    mean_wind_m_s: Optional[float]
    max_gust_m_s: Optional[float]
    mean_relative_humidity_pct: Optional[float]
    precipitation_detected: bool
    snowfall_detected: bool


@dataclass(frozen=True)
class SWP25Assessment:
    overall_level: int
    verdict: str
    summary: str
    bag_status: str
    comfort_margin_c: float
    limit_margin_c: Optional[float]
    extreme_margin_c: Optional[float]
    pad_status: str
    pad_r_value: Optional[float]
    input_completeness: str
    completeness_note: str
    bsa_m2: Optional[float]
    bsa_per_kg: Optional[float]
    relative_bsa_per_kg: Optional[float]
    external_convection_coefficient_w_m2k: Optional[float]
    profile: Optional[NightProfileSummary]
    warnings: tuple[str, ...]
    diagnostics: tuple[str, ...]
    model_note: str
    indoor_dew_point_c: Optional[float]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _finite(name: str, value: Any, *, required: bool = False) -> Optional[float]:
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


def body_surface_area_m2(height_cm: float, weight_kg: float) -> float:
    """Gehan–George BSA estimate; context only, not a standalone risk score."""
    h = _finite("신장", height_cm, required=True)
    w = _finite("체중", weight_kg, required=True)
    if not 100 <= h <= 230 or not 30 <= w <= 250:
        raise ValueError("신장 또는 체중 입력 범위를 확인해 주세요.")
    return 0.02350 * (h ** 0.42246) * (w ** 0.51456)


def _safe_timestamp(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _profile_values(profile: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    seen = set()
    for item in profile or []:
        if not isinstance(item, dict):
            continue
        timestamp = _safe_timestamp(item.get("time") or item.get("timestamp"))
        temp = _finite("시간별 기온", item.get("temperature_c", item.get("temperature_2m")))
        if timestamp is None or temp is None:
            continue
        key = timestamp.isoformat()
        if key in seen:
            continue
        seen.add(key)
        normalized.append({
            "time": timestamp,
            "temperature_c": temp,
            "wind_m_s": _finite("시간별 풍속", item.get("wind_m_s", item.get("wind_speed_10m"))),
            "gust_m_s": _finite("시간별 돌풍", item.get("gust_m_s", item.get("wind_gusts_10m"))),
            "humidity_pct": _finite("시간별 습도", item.get("humidity_pct", item.get("relative_humidity_2m"))),
            "precipitation_mm": _finite("시간별 강수량", item.get("precipitation_mm", item.get("precipitation"))),
            "precipitation_probability_pct": _finite("시간별 강수확률", item.get("precipitation_probability_pct", item.get("precipitation_probability"))),
            "snowfall_cm": _finite("시간별 적설", item.get("snowfall_cm", item.get("snowfall"))),
        })
    normalized.sort(key=lambda x: x["time"])
    for item in normalized:
        if item["humidity_pct"] is not None and not 0 <= item["humidity_pct"] <= 100:
            raise ValueError("시간별 습도는 0~100% 범위여야 합니다.")
        for key in ("wind_m_s", "gust_m_s", "precipitation_mm", "precipitation_probability_pct", "snowfall_cm"):
            value = item[key]
            if value is not None and value < 0:
                raise ValueError("시간별 풍속·강수·적설 값은 음수일 수 없습니다.")
    return normalized


def _segment_below_area(temp_a: float, temp_b: float, threshold: float, duration_h: float) -> tuple[float, float]:
    """Return (hours below threshold, degree-hours deficit) for a linear segment."""
    da = threshold - temp_a
    db = threshold - temp_b
    if da > 0 and db > 0:
        return duration_h, duration_h * (da + db) / 2.0
    if da <= 0 and db <= 0:
        return 0.0, 0.0
    if da > 0:
        fraction = da / (da - db)
        return duration_h * fraction, duration_h * fraction * da / 2.0
    fraction = db / (db - da)
    return duration_h * fraction, duration_h * fraction * db / 2.0


def summarize_night_profile(
    profile: Iterable[dict[str, Any]], comfort_c: float, limit_c: Optional[float] = None,
    *, max_gap_hours: float = 1.5,
) -> Optional[NightProfileSummary]:
    """Summarize valid hourly samples; integrates only short adjacent gaps."""
    points = _profile_values(profile)
    if not points:
        return None
    comfort = _finite("Comfort", comfort_c, required=True)
    limit = _finite("Limit", limit_c)
    temps = [p["temperature_c"] for p in points]
    pair_hours = 0.0
    weighted_temp = 0.0
    cold_hours = cold_degree_hours = limit_hours = 0.0
    for a, b in zip(points, points[1:]):
        dt = (b["time"] - a["time"]).total_seconds() / 3600.0
        if dt <= 0 or dt > max_gap_hours:
            continue
        pair_hours += dt
        weighted_temp += ((a["temperature_c"] + b["temperature_c"]) / 2.0) * dt
        h, degree = _segment_below_area(a["temperature_c"], b["temperature_c"], comfort, dt)
        cold_hours += h
        cold_degree_hours += degree
        if limit is not None:
            h_limit, _ = _segment_below_area(a["temperature_c"], b["temperature_c"], limit, dt)
            limit_hours += h_limit

    def mean_of(key: str) -> Optional[float]:
        values = [p[key] for p in points if p[key] is not None]
        return sum(values) / len(values) if values else None

    return NightProfileSummary(
        point_count=len(points),
        covered_hours=pair_hours,
        min_temperature_c=min(temps),
        mean_temperature_c=(weighted_temp / pair_hours if pair_hours else sum(temps) / len(temps)),
        max_temperature_c=max(temps),
        hours_below_comfort=cold_hours,
        degree_hours_below_comfort_c_h=cold_degree_hours,
        hours_below_limit=(limit_hours if limit is not None else None),
        mean_wind_m_s=mean_of("wind_m_s"),
        max_gust_m_s=max((p["gust_m_s"] for p in points if p["gust_m_s"] is not None), default=None),
        mean_relative_humidity_pct=mean_of("humidity_pct"),
        precipitation_detected=any(
            (p["precipitation_mm"] or 0) > 0 or (p["precipitation_probability_pct"] or 0) >= 60
            for p in points
        ),
        snowfall_detected=any((p["snowfall_cm"] or 0) > 0 for p in points),
    )


def magnus_dew_point_c(temp_c: float, humidity_pct: float) -> float:
    temp = _finite("기온", temp_c, required=True)
    humidity = _finite("습도", humidity_pct, required=True)
    if not 0 < humidity <= 100:
        raise ValueError("이슬점 계산을 위한 습도는 0% 초과 100% 이하여야 합니다.")
    a, b = 17.62, 243.12
    gamma = math.log(humidity / 100.0) + (a * temp) / (b + temp)
    return (b * gamma) / (a - gamma)


def evaluate_swp_v25(
    *, ambient_min_c: float, ambient_avg_c: float, comfort_c: float,
    limit_c: Optional[float] = None, extreme_c: Optional[float] = None,
    pad_r_value: Optional[float] = None, wind_m_s: Optional[float] = None,
    gust_m_s: Optional[float] = None, humidity_pct: Optional[float] = None,
    precipitation: str = "없음", ground: str = "건조", shelter: str = "일반",
    ventilation: str = "보통", sensitivity_index: Optional[int] = None,
    user_height_cm: Optional[float] = None, user_weight_kg: Optional[float] = None,
    bag_user_height_max_cm: Optional[float] = None,
    night_profile: Optional[Iterable[dict[str, Any]]] = None,
    tent_name: Optional[str] = None, tent_rated_capacity: Any = None,
    tent_wall_type: str = "미확인", actual_people: int = 1,
    bag_condition: str = "건조", clothing: str = "미입력",
    indoor_temp_c: Optional[float] = None,
    indoor_humidity_pct: Optional[float] = None,
) -> SWP25Assessment:
    minimum = _finite("예상 최저기온", ambient_min_c, required=True)
    average = _finite("예상 평균기온", ambient_avg_c, required=True)
    comfort = _finite("침낭 Comfort", comfort_c, required=True)
    wind = _finite("평균 풍속", wind_m_s)
    gust = _finite("돌풍", gust_m_s)
    humidity = _finite("습도", humidity_pct)
    if humidity is not None and not 0 <= humidity <= 100:
        raise ValueError("습도는 0~100% 범위여야 합니다.")
    profile_points = _profile_values(night_profile or [])
    profile = summarize_night_profile(profile_points, comfort, limit_c)
    # When an hourly profile is supplied, it is the authoritative temperature
    # input; stale/disabled manual min/mean fields must not block that analysis.
    if profile is None and minimum > average:
        raise ValueError("예상 최저기온은 평균기온보다 높을 수 없습니다.")
    if profile is not None:
        minimum = profile.min_temperature_c
        average = profile.mean_temperature_c
        if profile.mean_wind_m_s is not None:
            wind = profile.mean_wind_m_s
        if profile.max_gust_m_s is not None:
            gust = profile.max_gust_m_s
        if profile.mean_relative_humidity_pct is not None:
            humidity = profile.mean_relative_humidity_pct
        if profile.snowfall_detected:
            precipitation = "눈"
        elif profile.precipitation_detected and precipitation == "없음":
            precipitation = "강수 가능"

    base = swp_v2_engine.evaluate_swp_v2(
        ambient_min_c=minimum, comfort_c=comfort, limit_c=limit_c,
        extreme_c=extreme_c, pad_r_value=pad_r_value,
        wind_m_s=wind, gust_m_s=gust, humidity_pct=humidity,
        precipitation=precipitation, ground=ground, shelter=shelter,
        ventilation=ventilation, sensitivity_index=sensitivity_index,
        user_height_cm=user_height_cm, user_weight_kg=user_weight_kg,
        bag_user_height_max_cm=bag_user_height_max_cm,
    )

    bsa = ratio = relative = None
    if user_height_cm is not None and user_weight_kg is not None:
        bsa = body_surface_area_m2(user_height_cm, user_weight_kg)
        ratio = bsa / float(user_weight_kg)
        reference_bsa = body_surface_area_m2(170.0, 70.0)
        relative = ratio / (reference_bsa / 70.0)

    # The researched h=5+3.5v expression is surfaced only as an outdoor
    # convection diagnostic. It is not multiplied by bag R or turned into °C.
    h_external = (5.0 + 3.5 * wind) if wind is not None else None
    warnings = list(base.warnings)
    diagnostics: list[str] = []
    if profile is None:
        diagnostics.append("시간별 야간 예보가 없어 최저·평균기온 입력으로 평가했습니다.")
    else:
        diagnostics.append(
            f"야간 프로파일 {profile.point_count}개 시점 / 연속 구간 {profile.covered_hours:.1f}시간 분석. "
            f"Comfort 미만 {profile.hours_below_comfort:.1f}시간, 누적 온도 부족도 "
            f"{profile.degree_hours_below_comfort_c_h:.1f} °C·h."
        )
        if profile.covered_hours < 8:
            warnings.append("시간별 예보의 연속 커버리지가 8시간 미만입니다. 야간 전체를 대표하지 않을 수 있습니다.")
        if profile.hours_below_comfort > 0:
            warnings.append("야간 일부 시간대가 침낭 Comfort 기준보다 낮습니다. 최저점뿐 아니라 지속 시간도 확인하세요.")
        if profile.hours_below_limit is not None and profile.hours_below_limit > 0:
            warnings.append("야간 예보에 침낭 Limit 기준 미만 시간이 포함됩니다.")
    if wind is not None and wind >= 5:
        warnings.append("평균 풍속이 5 m/s 이상입니다. 설치 방향·팩다운·쉘터 외풍을 확인하세요.")
    if gust is not None and gust >= 10:
        warnings.append("돌풍이 10 m/s 이상으로 예보됩니다. 텐트 제조사의 내풍 한계와 공식 기상특보를 확인하세요.")
    if humidity is not None and humidity >= 85:
        warnings.append("상대습도가 높은 조건입니다. 침낭과 의류가 젖지 않도록 관리하세요.")
    if bag_condition in ("축축함", "젖음"):
        warnings.append(f"침낭 상태가 '{bag_condition}'으로 입력되었습니다. 충전재 습윤은 보온 성능을 낮출 수 있습니다.")
    if clothing and clothing not in ("미입력", "일반 수면복"):
        diagnostics.append(f"추가 의류: {clothing} — CLO 정보가 없어 등급에 수치 환산하지 않았습니다.")
    if tent_name:
        capacity = parse_rated_capacity(tent_rated_capacity)
        if capacity is not None and int(actual_people) > capacity:
            warnings.append(f"실제 사용 인원 {actual_people}명이 {tent_name} 표기 정원 {capacity}인용을 초과합니다.")
        diagnostics.append(
            f"텐트: {tent_name} / 표기 정원 {tent_rated_capacity or '미확인'} / 벽체 구조 {tent_wall_type or '미확인'} / 실제 사용 {actual_people}명."
        )
    if bsa is not None and ratio is not None and relative is not None:
        diagnostics.append(
            f"Gehan–George 체표면적 추정 {bsa:.2f} m², 체표면적/체중 {ratio:.4f} m²/kg "
            f"(170 cm·70 kg 기준 {relative:.3f}배). 체형 맥락 지표이며 판정 점수에 직접 가산하지 않았습니다."
        )
    if h_external is not None:
        diagnostics.append(
            f"외부 대류계수 참고치 h≈5+3.5v = {h_external:.1f} W/m²·K. "
            "개방 대기 진단값이며 텐트·침낭 내부의 실제 열전달계수로 간주하지 않았습니다."
        )

    indoor_dew_point = None
    indoor_t = _finite("실내 온도", indoor_temp_c)
    indoor_rh = _finite("실내 습도", indoor_humidity_pct)
    if indoor_t is not None and indoor_rh is not None:
        indoor_dew_point = magnus_dew_point_c(indoor_t, indoor_rh)
        diagnostics.append(
            f"실내 실측 온습도로 계산한 이슬점: {indoor_dew_point:.1f}°C. "
            "이 값은 공기 상태의 계산값이며 결로 발생 여부·위험도를 예측하지 않습니다."
        )

    # The v2 grade remains the known-boundary gate. v2.5 adds exposure and
    # context diagnostics but does not invent unvalidated weights or temperatures.
    diagnostics.append(
        "종합 5단계 판정은 침낭 제조사 온도 경계와 매트 R-value의 보수적 분류를 유지합니다. "
        "바람·습윤·체형·의류는 독립 진단/경고로 제공하며 임의의 °C 페널티로 합산하지 않습니다. "
        "결로 발생 여부나 위험등급은 예측하지 않습니다."
    )
    missing = []
    for label, value in (("침낭 Limit", limit_c), ("침낭 Extreme", extreme_c),
                         ("매트 R-value", pad_r_value), ("평균 풍속", wind),
                         ("습도", humidity), ("시간별 야간 예보", profile),
                         ("텐트 정보", tent_name)):
        if value is None:
            missing.append(label)
    if len(missing) >= 4:
        input_completeness = "낮음"
    elif missing:
        input_completeness = "보통"
    else:
        input_completeness = "높음"
    completeness_note = (
        "입력 누락: " + ", ".join(missing)
        if missing else
        "주요 장비·기상 항목이 입력되었습니다. 이는 입력 충실도이며 예측 정확도나 현장 안전 신뢰도를 뜻하지 않습니다."
    )
    model_note = (
        "SWP v2.5 하이브리드 참고 모델. ISO 침낭 Comfort/Limit/Extreme 등급은 온도 경계로만 사용하고 "
        "ASTM 매트 R-value를 임의로 ℃ 또는 침낭 R값으로 변환하지 않습니다. "
        "시간별 기온은 Comfort 미만 지속시간과 누적 온도 부족도(°C·h)로 요약합니다. "
        "이는 체온 변화·저체온증·생존시간 예측이 아니며 실제 야영 안전을 보증하지 않습니다."
    )
    return SWP25Assessment(
        overall_level=base.overall_level, verdict=base.verdict, summary=base.summary,
        bag_status=base.bag_status, comfort_margin_c=minimum - comfort,
        limit_margin_c=(minimum - float(limit_c)) if limit_c is not None else None,
        extreme_margin_c=(minimum - float(extreme_c)) if extreme_c is not None else None,
        pad_status=base.pad_status, pad_r_value=base.pad_r_value,
        input_completeness=input_completeness, completeness_note=completeness_note,
        bsa_m2=bsa, bsa_per_kg=ratio, relative_bsa_per_kg=relative,
        external_convection_coefficient_w_m2k=h_external,
        profile=profile, warnings=tuple(dict.fromkeys(warnings)),
        diagnostics=tuple(diagnostics), model_note=model_note,
        indoor_dew_point_c=indoor_dew_point,
    )
