import pytest
from fastapi.testclient import TestClient

# Provide a lightweight stub for the 'openai' module to avoid test-time import issues.
# This keeps tests isolated from external services used in app.main.
import sys
import types

if "openai" not in sys.modules:
	openai_stub = types.ModuleType("openai")

	class _DummyCompletions:
		def create(self, **kwargs):
			class _Choice:
				def __init__(self):
					self.message = types.SimpleNamespace(content="stub")

			return types.SimpleNamespace(choices=[_Choice()])

	class _DummyChat:
		def __init__(self):
			self.completions = _DummyCompletions()

	class _DummyOpenAI:
		def __init__(self, **kwargs):
			self.chat = _DummyChat()

	openai_stub.OpenAI = _DummyOpenAI
	sys.modules["openai"] = openai_stub

# Import the FastAPI app
from app.main import app

# Try to import DB dependency for override; tolerate missing during early TDD
try:
	from sqlalchemy import create_engine
	from sqlalchemy.pool import StaticPool
	from sqlalchemy.orm import sessionmaker
	from app.database import get_db  # type: ignore
	try:
		# Optional: if models exist, we can create/drop tables on the test engine
		from app import models  # type: ignore
		MODELS_BASE = getattr(models, "Base", None)
	except Exception:
		MODELS_BASE = None
except Exception:
	get_db = None
	MODELS_BASE = None
	create_engine = None
	sessionmaker = None


@pytest.fixture()
def client():
	"""Provide a TestClient with an in-memory SQLite DB override if available."""
	# Arrange: set up an isolated in-memory DB and override dependency
	override_applied = False
	if get_db and create_engine and sessionmaker:
		test_engine = create_engine(
			"sqlite://",
			connect_args={"check_same_thread": False},
			poolclass=StaticPool,
		)
		TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

		if MODELS_BASE is not None:
			MODELS_BASE.metadata.create_all(bind=test_engine)

		def override_get_db():
			db = TestingSessionLocal()
			try:
				yield db
			finally:
				db.close()

		app.dependency_overrides[get_db] = override_get_db
		override_applied = True

	test_client = TestClient(app)

	yield test_client

	# Assert/Teardown: remove overrides and drop tables if created
	if override_applied:
		app.dependency_overrides.pop(get_db, None)
		if MODELS_BASE is not None:
			MODELS_BASE.metadata.drop_all(bind=test_engine)  # type: ignore[name-defined]


# ----------- Helper utilities -----------
def create_employee_payload(
	full_name: str = "Alice Johnson",
	job_title: str = "Software Engineer",
	country: str = "USA",
	salary: float = 120000.0,
):
	return {
		"full_name": full_name,
		"job_title": job_title,
		"country": country,
		"salary": salary,
	}


def post_employee(client: TestClient, payload: dict):
	return client.post("/employees", json=payload)


# ----------- POST /employees -----------
def test_post_employee_creates_record(client: TestClient):
	# Arrange
	payload = create_employee_payload()

	# Act
	res = post_employee(client, payload)

	# Assert
	assert res.status_code in (201, 200)
	data = res.json()
	assert "id" in data
	assert data["full_name"] == payload["full_name"]
	assert data["job_title"] == payload["job_title"]
	assert data["country"] == payload["country"]
	assert data["salary"] == payload["salary"]


def test_post_employee_validation_missing_fields(client: TestClient):
	# Arrange: missing 'job_title' and 'salary'
	payload = {
		"full_name": "Bob Smith",
		"country": "Canada",
	}

	# Act
	res = post_employee(client, payload)

	# Assert: FastAPI/Pydantic typically returns 422 for validation errors
	assert res.status_code == 422


def test_post_employee_validation_negative_salary(client: TestClient):
	# Arrange
	payload = create_employee_payload(salary=-5000.0)

	# Act
	res = post_employee(client, payload)

	# Assert
	assert res.status_code in (400, 422)


def test_post_employee_edgecase_zero_salary(client: TestClient):
	# Arrange: zero salary edge case (allowed by some systems)
	payload = create_employee_payload(salary=0.0)

	# Act
	res = post_employee(client, payload)

	# Assert: accept zero salary unless business rules forbid it
	assert res.status_code in (201, 200)
	data = res.json()
	assert data["salary"] == 0.0


def test_post_employee_edgecase_extremely_long_name(client: TestClient):
	# Arrange: extremely long full_name
	long_name = "A" * 512
	payload = create_employee_payload(full_name=long_name)

	# Act
	res = post_employee(client, payload)

	# Assert: either accepted or validated; prefer acceptance unless specified
	assert res.status_code in (201, 200)
	assert res.json()["full_name"] == long_name


# ----------- GET /employees -----------
def test_get_employees_lists_multiple_records(client: TestClient):
	# Arrange
	p1 = create_employee_payload(full_name="Jane Doe", job_title="Analyst", country="UK", salary=70000)
	p2 = create_employee_payload(full_name="Mark Lee", job_title="Manager", country="USA", salary=95000)
	r1 = post_employee(client, p1)
	r2 = post_employee(client, p2)
	assert r1.status_code in (201, 200)
	assert r2.status_code in (201, 200)

	# Act
	res = client.get("/employees")

	# Assert
	assert res.status_code == 200
	items = res.json()
	assert isinstance(items, list)
	full_names = {item["full_name"] for item in items}
	assert {"Jane Doe", "Mark Lee"}.issubset(full_names)


def test_get_employee_by_id_returns_record(client: TestClient):
	# Arrange
	payload = create_employee_payload(full_name="Cathy Brown", job_title="Designer", country="USA", salary=80000)
	create_res = post_employee(client, payload)
	assert create_res.status_code in (201, 200)
	emp_id = create_res.json()["id"]

	# Act
	res = client.get(f"/employees/{emp_id}")

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["id"] == emp_id
	assert data["full_name"] == "Cathy Brown"


def test_get_employee_by_id_404_when_missing(client: TestClient):
	# Arrange: choose a non-existent ID
	missing_id = 999999

	# Act
	res = client.get(f"/employees/{missing_id}")

	# Assert
	assert res.status_code == 404


# ----------- PUT /employees/{id} -----------
def test_put_employee_partial_update(client: TestClient):
	# Arrange: create initial record
	payload = create_employee_payload(full_name="Dana White", job_title="QA", country="USA", salary=60000)
	create_res = post_employee(client, payload)
	assert create_res.status_code in (201, 200)
	emp_id = create_res.json()["id"]

	# Act: partial update (only job_title)
	update_payload = {"job_title": "Senior QA"}
	res = client.put(f"/employees/{emp_id}", json=update_payload)

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["id"] == emp_id
	assert data["job_title"] == "Senior QA"
	# unchanged fields
	assert data["full_name"] == payload["full_name"]
	assert data["country"] == payload["country"]
	assert data["salary"] == payload["salary"]


# ----------- DELETE /employees/{id} -----------
def test_delete_employee_removes_record(client: TestClient):
	# Arrange: create record then delete
	payload = create_employee_payload(full_name="Evan Green", job_title="Support", country="Canada", salary=55000)
	create_res = post_employee(client, payload)
	assert create_res.status_code in (201, 200)
	emp_id = create_res.json()["id"]

	# Act
	del_res = client.delete(f"/employees/{emp_id}")

	# Assert
	assert del_res.status_code in (204, 200)

	# Act: try to fetch deleted record
	get_res = client.get(f"/employees/{emp_id}")

	# Assert
	assert get_res.status_code == 404

