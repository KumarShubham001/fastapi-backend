from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


# ---------------- Employee Schemas ----------------
class EmployeeBase(BaseModel):
	full_name: str
	job_title: str
	country: str
	salary: float = Field(ge=0)


class EmployeeCreate(EmployeeBase):
	pass


class EmployeeUpdate(BaseModel):
	full_name: Optional[str] = None
	job_title: Optional[str] = None
	country: Optional[str] = None
	salary: Optional[float] = Field(default=None, ge=0)


class EmployeeOut(EmployeeBase):
	id: int

	class Config:
		from_attributes = True


# ---------------- Salary Schemas ----------------
class SalaryBase(BaseModel):
	amount: float = Field(ge=0)
	effective_date: Optional[date] = None


class SalaryCreate(SalaryBase):
	employee_id: int


class SalaryUpdate(BaseModel):
	amount: Optional[float] = Field(default=None, ge=0)
	effective_date: Optional[date] = None


class SalaryOut(SalaryBase):
	id: int
	employee_id: int

	class Config:
		from_attributes = True
