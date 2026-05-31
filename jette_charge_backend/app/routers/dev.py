from typing import Optional

from fastapi import APIRouter, Query

from app.external.keco_client import KecoEvChargerClient

router = APIRouter(prefix="/dev", tags=["dev"])


@router.get("/external/keco/charger-info")
async def get_external_keco_charger_info(
    zcode: Optional[str] = Query(default="47"),
    zscode: Optional[str] = Query(default="47190"),
    pageNo: int = Query(default=1, ge=1),
    numOfRows: int = Query(default=10, ge=1, le=9999),
):
    try:
        client = KecoEvChargerClient()
        payload = await client.get_charger_info(
            page_no=pageNo,
            num_of_rows=numOfRows,
            zcode=zcode,
            zscode=zscode,
        )

        return {
            "success": True,
            "message": "한국환경공단 충전소 정보 원본 조회 성공",
            "data": payload,
        }

    except RuntimeError as e:
        return {
            "success": False,
            "message": "한국환경공단 충전소 정보 API 호출 실패. 외부 API 서버 문제일 수 있습니다.",
            "data": {
                "source": "KOREA_ENVIRONMENT_CORPORATION",
                "operation": "getChargerInfo",
                "status": "EXTERNAL_API_ERROR",
                "targetRegion": {
                    "zcode": zcode,
                    "zscode": zscode,
                },
                "detail": str(e),
            },
        }

    except Exception as e:
        return {
            "success": False,
            "message": "충전소 정보 원본 조회 중 서버 내부 오류가 발생했습니다.",
            "data": {
                "source": "SERVER",
                "operation": "getChargerInfo",
                "status": "INTERNAL_ERROR",
                "detail": str(e),
            },
        }


@router.get("/external/keco/charger-status")
async def get_external_keco_charger_status(
    zcode: Optional[str] = Query(default="47"),
    zscode: Optional[str] = Query(default="47190"),
    period: int = Query(default=5, ge=1, le=10),
    pageNo: int = Query(default=1, ge=1),
    numOfRows: int = Query(default=10, ge=1, le=9999),
):
    try:
        client = KecoEvChargerClient()
        payload = await client.get_charger_status(
            page_no=pageNo,
            num_of_rows=numOfRows,
            period=period,
            zcode=zcode,
            zscode=zscode,
        )

        return {
            "success": True,
            "message": "한국환경공단 충전기 상태 원본 조회 성공",
            "data": payload,
        }

    except RuntimeError as e:
        return {
            "success": False,
            "message": "한국환경공단 충전기 상태 API 호출 실패. 외부 API 서버 문제일 수 있습니다.",
            "data": {
                "source": "KOREA_ENVIRONMENT_CORPORATION",
                "operation": "getChargerStatus",
                "status": "EXTERNAL_API_ERROR",
                "targetRegion": {
                    "zcode": zcode,
                    "zscode": zscode,
                },
                "period": period,
                "detail": str(e),
            },
        }

    except Exception as e:
        return {
            "success": False,
            "message": "충전기 상태 원본 조회 중 서버 내부 오류가 발생했습니다.",
            "data": {
                "source": "SERVER",
                "operation": "getChargerStatus",
                "status": "INTERNAL_ERROR",
                "detail": str(e),
            },
        }