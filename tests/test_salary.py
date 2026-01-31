import pytest
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_db
from app import models


@pytest.fixture()
def client():
	# Arrange: shared in-memory DB for all requests in a test
	test_engine = create_engine(
		"sqlite://",
		connect_args={"check_same_thread": False},
		poolclass=StaticPool,
	)
	TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
	models.Base.metadata.create_all(bind=test_engine)

	def override_get_db():
		db = TestingSessionLocal()
		try:
			yield db
		finally:
			db.close()

	app.dependency_overrides[get_db] = override_get_db
	test_client = TestClient(app)

	yield test_client

	app.dependency_overrides.pop(get_db, None)


def create_employee_payload(full_name: str, job_title: str, country: str, salary: float):
	return {
		"full_name": full_name,
		"job_title": job_title,
		"country": country,
		"salary": salary,
	}


# ---------- GET /employees/{id}/salary ----------
def test_salary_calculation_india(client: TestClient):
	# Arrange
	payload = create_employee_payload("Indu Sharma", "Engineer", "India", 100000.0)
	create_res = client.post("/employees", json=payload)
	assert create_res.status_code in (200, 201)
	emp_id = create_res.json()["id"]

	# Act
	res = client.get(f"/employees/{emp_id}/salary")

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["gross"] == 100000.0
	assert pytest.approx(data["net"], rel=1e-9) == 100000.0 * 0.9
	assert data["tds_rate"] == 0.10


def test_salary_calculation_usa(client: TestClient):
	# Arrange
	payload = create_employee_payload("John Doe", "Engineer", "USA", 100000.0)
	create_res = client.post("/employees", json=payload)
	assert create_res.status_code in (200, 201)
	emp_id = create_res.json()["id"]

	# Act
	res = client.get(f"/employees/{emp_id}/salary")

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["gross"] == 100000.0
	assert pytest.approx(data["net"], rel=1e-9) == 100000.0 * 0.88
	assert data["tds_rate"] == 0.12


def test_salary_calculation_uk_neutral(client: TestClient):
	# Arrange
	payload = create_employee_payload("Jane Smith", "Analyst", "UK", 85000.0)
	create_res = client.post("/employees", json=payload)
	assert create_res.status_code in (200, 201)
	emp_id = create_res.json()["id"]

	# Act
	res = client.get(f"/employees/{emp_id}/salary")

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["gross"] == 85000.0
	assert pytest.approx(data["net"], rel=1e-9) == 85000.0
	assert data["tds_rate"] == 0.0


def test_salary_calculation_zero_gross(client: TestClient):
	# Arrange
	payload = create_employee_payload("Zero Pay", "Intern", "India", 0.0)
	create_res = client.post("/employees", json=payload)
	assert create_res.status_code in (200, 201)
	emp_id = create_res.json()["id"]

	# Act
	res = client.get(f"/employees/{emp_id}/salary")

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["gross"] == 0.0
	assert data["net"] == 0.0


def test_salary_calculation_missing_employee_404(client: TestClient):
	# Arrange
	missing_id = 123456789

	# Act
	res = client.get(f"/employees/{missing_id}/salary")

	# Assert
	assert res.status_code == 404


def test_salary_calculation_large_values(client: TestClient):
	# Arrange
	big_salary = 1_000_000_000_000.0  # 1e12
	payload = create_employee_payload("Big Earner", "Engineer", "USA", big_salary)
	create_res = client.post("/employees", json=payload)
	assert create_res.status_code in (200, 201)
	emp_id = create_res.json()["id"]

	# Act
	res = client.get(f"/employees/{emp_id}/salary")

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["gross"] == big_salary
	assert pytest.approx(data["net"], rel=1e-9) == big_salary * 0.88

