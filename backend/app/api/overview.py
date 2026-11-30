"""市场概览：KPI + 仪表盘指数。

日期规则：前端传入的 date 是"用户选择的日期"，接口返回的 date 是"实际有数据的交易日"。
非交易日（周末/节假日）自动回退到不晚于该日期的最近一个有快照的交易日。
"""
from datetime import date as date_cls

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import DailyPrice, DailySentiment
from ..repositories import sentiment_repository
from ..schemas.response import ok

router = APIRouter(tags=["overview"])


@router.get("/overview")
def overview(
    variety: str = Query("RB"),
    date: str = Query(None),
    db: Session = Depends(get_db),
):
    requested = date_cls.fromisoformat(date) if date else None

    # 非交易日回退：取不晚于请求日期的最近一条快照
    trade_date = sentiment_repository.latest_date_on_or_before(db, variety, requested)

    snap = None
    price = None
    if trade_date:
        snap = (
            db.query(DailySentiment)
            .filter(
                DailySentiment.variety_code == variety,
                DailySentiment.trade_date == trade_date,
            )
            .first()
        )
        price = (
            db.query(DailyPrice)
            .filter(
                DailyPrice.variety_code == variety,
                DailyPrice.trade_date == trade_date,
            )
            .first()
        )

    data = {
        "variety": variety,
        "date": trade_date.isoformat() if trade_date else None,
        "requestedDate": requested.isoformat() if requested else None,
        "bull": snap.bull_count if snap else 0,
        "bear": snap.bear_count if snap else 0,
        "flat": snap.flat_count if snap else 0,
        "total": snap.institution_count if snap else 0,
        "consensusIndex": float(snap.consensus_index) if snap and snap.consensus_index is not None else None,
        "closePrice": float(price.close_price) if price and price.close_price is not None else None,
        "changePct": float(price.change_pct) if price and price.change_pct is not None else None,
        "reportCount": snap.report_count if snap else 0,
        "institutionCount": snap.institution_count if snap else 0,
        "updatedAt": snap.updated_at.strftime("%H:%M:%S") if snap and snap.updated_at else None,
    }
    return ok(data)
