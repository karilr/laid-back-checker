"""Persistence helpers for passing Weather Crosscheck hourly data into SWP v2.5."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

PROFILE_KEY = "swp25_night_profile"
FIELD_MAP = {
    "temperature_c": "temperature_2m",
    "wind_m_s": "wind_speed_10m",
    "gust_m_s": "wind_gusts_10m",
    "humidity_pct": "relative_humidity_2m",
    "precipitation_mm": "precipitation",
    "precipitation_probability_pct": "precipitation_probability",
    "snowfall_cm": "snowfall",
}
MODEL_LABELS = {
    "ECMWF IFS": "ECMWF",
    "NOAA GFS": "NOAA",
    "DWD ICON": "DWD",
}


def _finite_or_none(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def build_hourly_profile(
    cached_results: Mapping[str, Any],
    cached_indexes: Mapping[str, Mapping[str, int]],
    timestamps: Sequence[str],
    model: str,
) -> list[dict[str, Any]]:
    """Build the normalized SWP profile for one forecast model."""
    data = cached_results.get(model)
    if not isinstance(data, dict):
        raise ValueError("선택한 예보 모델의 자료가 없습니다.")
    hourly = data.get("hourly")
    if not isinstance(hourly, dict):
        raise ValueError("선택한 예보 모델에 시간별 자료가 없습니다.")
    indexes = cached_indexes.get(model, {})
    if not isinstance(indexes, Mapping):
        raise ValueError("예보 시간 인덱스가 올바르지 않습니다.")

    profile: list[dict[str, Any]] = []
    for stamp in timestamps:
        idx = indexes.get(stamp)
        if not isinstance(idx, int) or idx < 0:
            continue
        point: dict[str, Any] = {"time": str(stamp)}
        for target, source in FIELD_MAP.items():
            values = hourly.get(source, [])
            value = values[idx] if isinstance(values, list) and idx < len(values) else None
            point[target] = _finite_or_none(value)
        if point["temperature_c"] is not None:
            profile.append(point)

    if len(profile) < 2:
        raise ValueError("SWP에 전달할 시간별 기온 자료가 충분하지 않습니다.")
    return profile


def save_hourly_profile(
    save_path: str | Path,
    profile: Sequence[Mapping[str, Any]],
    *,
    location: str,
    date: str,
    model: str,
    source: str = "Open-Meteo",
) -> dict[str, Any]:
    """Atomically merge a profile into the shared app save file."""
    path = Path(save_path)
    clean_profile = [dict(point) for point in profile if isinstance(point, Mapping)]
    if len(clean_profile) < 2 or not all(
        isinstance(point.get("time"), str) and _finite_or_none(point.get("temperature_c")) is not None
        for point in clean_profile
    ):
        raise ValueError("저장할 시간별 예보 자료가 올바르지 않습니다.")

    payload: dict[str, Any] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"기존 개인 데이터 파일을 읽지 못했습니다: {exc}") from exc
        if not isinstance(loaded, dict):
            raise ValueError("기존 개인 데이터 형식이 올바르지 않아 예보를 저장하지 않았습니다.")
        payload = loaded

    stored = {
        "schema_version": 1,
        "profile": clean_profile,
        "location": str(location),
        "date": str(date),
        "model_label": MODEL_LABELS.get(model, str(model)),
        "model_id": str(model),
        "source": str(source),
    }
    payload[PROFILE_KEY] = stored
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        temp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        temp_path.replace(path)
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
    return stored


def load_hourly_profile(save_path: str | Path) -> dict[str, Any] | None:
    """Load the last profile; return None when no usable profile is present."""
    path = Path(save_path)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    stored = payload.get(PROFILE_KEY)
    if not isinstance(stored, dict) or not isinstance(stored.get("profile"), list):
        return None
    profile = [dict(point) for point in stored["profile"] if isinstance(point, dict)]
    profile = [
        point for point in profile
        if isinstance(point.get("time"), str)
        and _finite_or_none(point.get("temperature_c")) is not None
    ]
    if len(profile) < 2:
        return None
    return {**stored, "profile": profile}
