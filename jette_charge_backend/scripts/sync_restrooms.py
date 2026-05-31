"""
공공데이터 공공화장실 API → 구미·김천·칠곡 restrooms.json 생성.
좌표 없는 항목은 카카오 주소 검색 API로 보완.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.external.kakao_geocode import geocode_address  # noqa: E402

PAGE_SIZE = 100
DATA_PATH = ROOT / "app" / "data" / "restrooms.json"
GEOCODE_DELAY_SEC = 0.12

ADDR_RULES = {
    "구미": lambda a: "구미시" in a or ("구미" in a and "경상북" in a),
    "김천": lambda a: "김천시" in a or ("김천" in a and "경상북" in a),
    "칠곡": lambda a: "칠곡군" in a or ("칠곡" in a and "경상북" in a),
}


def fetch_json(url: str, retries: int = 4) -> dict:
    last_err = None

    for attempt in range(retries):
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            last_err = e
            time.sleep(0.5 * (attempt + 1))

    raise last_err  # type: ignore[misc]


def fetch_public_page(page: int, service_key: str) -> tuple[int, dict]:
    params = urllib.parse.urlencode(
        {
            "serviceKey": service_key,
            "pageNo": page,
            "numOfRows": PAGE_SIZE,
            "returnType": "json",
        }
    )

    url = f"https://apis.data.go.kr/1741000/public_restroom_info/info?{params}"
    return page, fetch_json(url)


def detect_region(address: str) -> str | None:
    for region, rule in ADDR_RULES.items():
        if rule(address):
            return region
    return None


def pick_address(row: dict) -> str:
    road = (row.get("LCTN_ROAD_NM_ADDR") or "").strip()
    lot = (row.get("LCTN_LOTNO_ADDR") or "").strip()
    return road or lot


def parse_coords(row: dict) -> tuple[float, float] | None:
    lat_s = (row.get("WGS84_LAT") or "").strip()
    lng_s = (row.get("WGS84_LOT") or "").strip()

    if not lat_s or not lng_s:
        return None

    try:
        return float(lat_s), float(lng_s)
    except ValueError:
        return None


def get_rows_from_response(data: dict) -> list[dict]:
    items = data.get("response", {}).get("body", {}).get("items", {})
    raw = items.get("item") if isinstance(items, dict) else []

    if raw is None:
        return []

    if isinstance(raw, dict):
        return [raw]

    if isinstance(raw, list):
        return raw

    return []


def get_total_count(data: dict) -> int:
    body = data.get("response", {}).get("body", {})
    value = body.get("totalCount") or 0

    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def fetch_all_regional_rows(service_key: str) -> list[dict]:
    first_page, first_data = fetch_public_page(1, service_key)

    total = get_total_count(first_data)
    pages = max(1, math.ceil(total / PAGE_SIZE))

    regional: list[dict] = []

    def ingest(data: dict) -> None:
        raw_rows = get_rows_from_response(data)

        for row in raw_rows:
            address = pick_address(row)
            region = detect_region(address)

            if region is None:
                continue

            regional.append(
                {
                    "region": region,
                    "row": row,
                    "address": address,
                }
            )

    ingest(first_data)

    print(f"total rows: {total}")
    print(f"total pages: {pages}")
    print(f"page 1 done, regional so far: {len(regional)}")

    if pages <= 1:
        return regional

    with ThreadPoolExecutor(max_workers=6) as ex:
        futures = {
            ex.submit(fetch_public_page, page, service_key): page
            for page in range(2, pages + 1)
        }

        done = 1

        for fut in as_completed(futures):
            _, data = fut.result()
            ingest(data)
            done += 1

            if done % 100 == 0 or done == pages:
                print(f"pages {done}/{pages}, regional {len(regional)}")

    return regional


def build_items(regional_rows: list[dict], kakao_key: str) -> list[dict]:
    items: list[dict] = []

    geocoded = 0
    skipped = 0

    for entry in regional_rows:
        row = entry["row"]
        address = entry["address"]
        region = entry["region"]

        coords = parse_coords(row)
        coord_source = "public"

        if coords is None and address:
            time.sleep(GEOCODE_DELAY_SEC)
            coords = geocode_address(address, kakao_key)

            if coords is not None:
                coord_source = "kakao_geocode"
                geocoded += 1
            else:
                skipped += 1
                continue

        elif coords is None:
            skipped += 1
            continue

        lat, lng = coords

        items.append(
            {
                "id": row.get("MNG_NO") or "",
                "name": row.get("RSTRM_NM") or "",
                "address": address,
                "region": region,
                "latitude": lat,
                "longitude": lng,
                "coordSource": coord_source,
                "phone": (row.get("TELNO") or "").strip(),
                "openTime": (row.get("OPN_HR_DTL") or row.get("OPN_HR") or "").strip(),
                "facilityType": (row.get("SE_NM") or "").strip(),
            }
        )

    print(f"items with coords: {len(items)}")
    print(f"geocoded: {geocoded}")
    print(f"skipped: {skipped}")

    return items


def main() -> None:
    load_dotenv(ROOT / ".env")

    public_key = os.getenv("PUBLIC_DATA_SERVICE_KEY", "").strip()
    kakao_key = os.getenv("KAKAO_REST_API_KEY", "").strip()

    if not public_key:
        raise SystemExit("PUBLIC_DATA_SERVICE_KEY를 .env에 설정하세요.")

    if not kakao_key:
        raise SystemExit("KAKAO_REST_API_KEY를 .env에 설정하세요.")

    print("공공화장실 데이터 수집 시작: 구미·김천·칠곡")

    regional_rows = fetch_all_regional_rows(public_key)
    print(f"regional raw rows: {len(regional_rows)}")

    print("좌표 없는 데이터는 카카오 주소 API로 보완합니다.")
    items = build_items(regional_rows, kakao_key)

    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "regions": list(ADDR_RULES.keys()),
        "count": len(items),
        "items": items,
    }

    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

    with DATA_PATH.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    by_region = {region: 0 for region in ADDR_RULES}
    by_source = {
        "public": 0,
        "kakao_geocode": 0,
    }

    for item in items:
        by_region[item["region"]] += 1
        by_source[item["coordSource"]] += 1

    print(f"saved: {DATA_PATH}")
    print(f"by region: {by_region}")
    print(f"by coord source: {by_source}")


if __name__ == "__main__":
    main()