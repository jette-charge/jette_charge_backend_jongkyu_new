from pathlib import Path
import json
import math

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/restrooms", tags=["Restrooms"])

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "restrooms.json"

_restrooms_cache: list[dict] | None = None


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius = 6371000.0

    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)

    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))


def load_restrooms() -> list[dict]:
    global _restrooms_cache

    if _restrooms_cache is not None:
        return _restrooms_cache

    if not DATA_PATH.exists():
        _restrooms_cache = []
        return _restrooms_cache

    with DATA_PATH.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    if isinstance(payload, list):
        _restrooms_cache = payload
    elif isinstance(payload, dict):
        _restrooms_cache = payload.get("items") or payload.get("restrooms") or []
    else:
        _restrooms_cache = []

    return _restrooms_cache


def get_float_value(item: dict, keys: list[str]) -> float | None:
    for key in keys:
        value = item.get(key)
        if value is None or value == "":
            continue

        try:
            return float(value)
        except ValueError:
            continue

    return None


@router.get("/nearby")
def get_nearby_restrooms(
    lat: float = Query(..., description="기준 위도"),
    lng: float = Query(..., description="기준 경도"),
    radius: int = Query(500, ge=1, le=5000, description="검색 반경 meter"),
    limit: int = Query(100, ge=1, le=200, description="최대 결과 수"),
):
    restrooms = load_restrooms()

    if not restrooms:
        raise HTTPException(
            status_code=503,
            detail="화장실 데이터가 없습니다. app/data/restrooms.json 파일을 확인하세요.",
        )

    results = []

    for item in restrooms:
        item_lat = get_float_value(item, ["lat", "latitude", "WGS84_LAT"])
        item_lng = get_float_value(item, ["lng", "longitude", "WGS84_LOT"])

        if item_lat is None or item_lng is None:
            continue

        distance = int(haversine_m(lat, lng, item_lat, item_lng))

        if distance > radius:
            continue

        results.append(
            {
                "name": item.get("name")
                or item.get("toilet_name")
                or item.get("RSTRM_NM")
                or "",
                "address": item.get("address")
                or item.get("LCTN_ROAD_NM_ADDR")
                or item.get("LCTN_LOTNO_ADDR")
                or "",
                "lat": item_lat,
                "lng": item_lng,
                "distanceMeter": distance,
                "operatingHours": item.get("operating_hours")
                or item.get("operatingHours")
                or item.get("openTime")
                or item.get("OPN_HR_DTL")
                or "",
                "phone": item.get("phone")
                or item.get("tel")
                or item.get("TELNO")
                or "",
                "category": "RESTROOM",
            }
        )

    results.sort(key=lambda x: x["distanceMeter"])

    return {
        "success": True,
        "message": "주변 공공화장실 조회 성공",
        "data": {
            "center": {
                "lat": lat,
                "lng": lng,
            },
            "radius": radius,
            "count": len(results[:limit]),
            "restrooms": results[:limit],
        },
    }