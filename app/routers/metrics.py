from typing import Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from .. import models


router = APIRouter(tags=["metrics"])


@router.get("/metrics/country")
def metrics_by_country(name: str, db: Session = Depends(get_db)) -> Dict:
    models.Base.metadata.create_all(bind=db.get_bind())
    q = db.query(func.min(models.Employee.salary), func.max(models.Employee.salary), func.avg(models.Employee.salary))
    q = q.filter(models.Employee.country == name)
    min_val, max_val, avg_val = q.one()

    if min_val is None:
        return {"country": name, "min": 0, "max": 0, "avg": 0}

    return {"country": name, "min": int(min_val), "max": int(max_val), "avg": float(avg_val)}


@router.get("/metrics/job-title")
def metrics_by_job_title(title: str, db: Session = Depends(get_db)) -> Dict:
    models.Base.metadata.create_all(bind=db.get_bind())
    q = db.query(func.avg(models.Employee.salary)).filter(models.Employee.job_title == title)
    avg_val = q.scalar()

    if avg_val is None:
        return {"title": title, "avg": 0}

    return {"title": title, "avg": float(avg_val)}
