from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas


router = APIRouter(tags=["salaries"])


@router.post("/salaries", response_model=schemas.SalaryOut, status_code=status.HTTP_201_CREATED)
def create_salary(payload: schemas.SalaryCreate, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    employee = db.query(models.Employee).get(payload.employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    salary = models.Salary(**payload.model_dump())
    db.add(salary)
    db.commit()
    db.refresh(salary)
    return salary


@router.get("/salaries", response_model=List[schemas.SalaryOut])
def list_salaries(db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    return db.query(models.Salary).all()


@router.get("/salaries/{salary_id}", response_model=schemas.SalaryOut)
def get_salary(salary_id: int, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    salary = db.query(models.Salary).get(salary_id)
    if not salary:
        raise HTTPException(status_code=404, detail="Salary not found")
    return salary


@router.put("/salaries/{salary_id}", response_model=schemas.SalaryOut)
def update_salary(salary_id: int, payload: schemas.SalaryUpdate, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    salary = db.query(models.Salary).get(salary_id)
    if not salary:
        raise HTTPException(status_code=404, detail="Salary not found")
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(salary, field, value)
    db.commit()
    db.refresh(salary)
    return salary


@router.delete("/salaries/{salary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_salary(salary_id: int, db: Session = Depends(get_db)):
    models.Base.metadata.create_all(bind=db.get_bind())
    salary = db.query(models.Salary).get(salary_id)
    if not salary:
        raise HTTPException(status_code=404, detail="Salary not found")
    db.delete(salary)
    db.commit()
    return None
