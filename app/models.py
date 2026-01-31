from sqlalchemy import Column, Integer, String, Float, ForeignKey, Date
from sqlalchemy.orm import relationship

from .database import Base


class Employee(Base):
	__tablename__ = "employees"

	id = Column(Integer, primary_key=True, index=True)
	full_name = Column(String, nullable=False)
	job_title = Column(String, nullable=False)
	country = Column(String, nullable=False)
	salary = Column(Float, nullable=False, default=0.0)

	salaries = relationship("Salary", back_populates="employee", cascade="all, delete-orphan")


class Salary(Base):
	__tablename__ = "salaries"

	id = Column(Integer, primary_key=True, index=True)
	employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
	amount = Column(Float, nullable=False)
	effective_date = Column(Date, nullable=True)

	employee = relationship("Employee", back_populates="salaries")
