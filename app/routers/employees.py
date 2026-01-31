from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas


router = APIRouter(tags=["employees"])


@router.post("/employees", response_model=schemas.EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(payload: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    # Ensure tables exist on the current database bind (handles in-memory test DB)
    models.Base.metadata.create_all(bind=db.get_bind())
    employee = models.Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@router.get("/employees", response_model=List[schemas.EmployeeOut])
def list_employees(db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    return db.query(models.Employee).all()


@router.get("/employees/{employee_id}", response_model=schemas.EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    employee = db.query(models.Employee).get(employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@router.put("/employees/{employee_id}", response_model=schemas.EmployeeOut)
def update_employee(employee_id: int, payload: schemas.EmployeeUpdate, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    employee = db.query(models.Employee).get(employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(employee, field, value)
    db.commit()
    db.refresh(employee)
    return employee


@router.delete("/employees/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    employee = db.query(models.Employee).get(employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    db.delete(employee)
    db.commit()
    return None


@router.get("/employees/{employee_id}/salary")
def calculate_employee_salary(employee_id: int, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    employee = db.query(models.Employee).get(employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    country = (employee.country or "").strip().lower()
    if country == "india":
        tds_rate = 0.10
    elif country == "usa":
        tds_rate = 0.12
    else:
        tds_rate = 0.0

    gross = float(employee.salary or 0.0)
    net = gross * (1 - tds_rate)
    return {"employee_id": employee.id, "gross": gross, "net": net, "tds_rate": tds_rate}
