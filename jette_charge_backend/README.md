
Swagger:

```text
http://127.0.0.1:8000/docs
```

## 핵심 API

```text
GET  /api/health
GET  /api/dev/external/keco/charger-info
GET  /api/dev/external/keco/charger-status
POST /api/admin/stations/sync
POST /api/admin/chargers/status/sync
GET  /api/stations/map
GET  /api/stations/nearby
GET  /api/stations/{stationId}
GET  /api/stations/{stationId}/chargers/status
GET  /api/charging-stats/regions
GET  /api/restrooms/nearby
```

## 데이터 흐름

1. `POST /api/admin/stations/sync`를 호출하면 한국환경공단 `getChargerInfo`를 호출한다.
2. 응답을 충전소와 충전기로 분리해 DB에 저장한다.
3. `POST /api/admin/chargers/status/sync`를 호출하면 한국환경공단 `getChargerStatus`를 호출한다.
4. 상태 데이터는 `charger:status:{stationId}:{chargerId}` 형태로 Redis에 저장한다.
5. 앱이 `GET /api/stations/nearby` 또는 `GET /api/stations/map`을 호출하면 DB의 정적 정보와 Redis의 상태 정보를 합쳐서 JSON으로 반환한다.

## 주의

- Redis가 꺼져 있어도 서버는 동작하지만, 상태 API는 `UNKNOWN` 또는 DB 기준 fallback이 될 수 있습니다.
