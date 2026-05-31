import json
import time
import urllib.parse
import urllib.request
from typing import Optional, Tuple


def geocode_address(
    address: str,
    kakao_key: str,
    retries: int = 3,
) -> Optional[Tuple[float, float]]:
    """카카오 주소 검색 API로 위도/경도 조회. 반환값: (lat, lng)."""
    query = address.strip()
    if not query:
        return None

    params = urllib.parse.urlencode({"query": query})
    url = f"https://dapi.kakao.com/v2/local/search/address.json?{params}"
    headers = {"Authorization": f"KakaoAK {kakao_key}"}

    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            documents = data.get("documents") or []
            if not documents:
                return None

            doc = documents[0]

            # 카카오는 x=경도, y=위도
            return float(doc["y"]), float(doc["x"])

        except Exception:
            time.sleep(0.4 * (attempt + 1))

    return None