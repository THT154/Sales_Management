"""Reports endpoints: analytics and Excel export."""
from __future__ import annotations

import io
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import manager
from ..models.sales import Invoice
from ..models.user import User

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("")
def reports(
    start: date,
    end: date,
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    rows = db.execute(
        select(Invoice.created_at, Invoice.total).where(
            Invoice.status == "PAID",
            Invoice.created_at >= datetime.combine(start, datetime.min.time()),
            Invoice.created_at < datetime.combine(end + timedelta(days=1), datetime.min.time()),
        )
    ).all()
    frame = pd.DataFrame([{"date": d.date().isoformat(), "revenue": float(v)} for d, v in rows])
    series = frame.groupby("date").revenue.sum() if not frame.empty else pd.Series(dtype=float)
    vals = frame.revenue.to_numpy(dtype=float) if not frame.empty else np.array([], dtype=float)
    return {
        "daily": [{"date": k, "revenue": float(v)} for k, v in series.items()],
        "total": float(vals.sum()),
        "average": float(vals.mean()) if vals.size else 0,
        "stddev": float(np.std(vals)) if vals.size else 0,
        "count": len(vals),
    }


@router.get("/export")
def export_report(
    start: date,
    end: date,
    db: Session = Depends(get_db),
    u: User = Depends(manager),
):
    rows = db.execute(
        select(Invoice.invoice_no, Invoice.created_at, Invoice.total, Invoice.status).where(
            Invoice.created_at >= datetime.combine(start, datetime.min.time()),
            Invoice.created_at < datetime.combine(end + timedelta(days=1), datetime.min.time()),
        )
    ).all()
    output = io.BytesIO()
    pd.DataFrame(rows, columns=["invoice_no", "date", "total", "status"]).to_excel(output, index=False)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=sales-report.xlsx"},
    )
