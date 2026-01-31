import pytest
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_db
from app import models


@pytest.fixture()
def seeded_client():
	# Arrange: shared in-memory DB and seed diverse employees
	engine = create_engine(
		"sqlite://",
		connect_args={"check_same_thread": False},
		poolclass=StaticPool,
	)
	Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
	models.Base.metadata.create_all(bind=engine)

	# Seed via ORM to satisfy "prepopulate data before metrics"
	db = Session()
	employees = [
		models.Employee(full_name="Alice", job_title="Engineer", country="India", salary=100_000),
		models.Employee(full_name="Bob", job_title="Engineer", country="India", salary=150_000),
		models.Employee(full_name="Cara", job_title="Analyst", country="India", salary=80_000),
		models.Employee(full_name="Dan", job_title="Engineer", country="USA", salary=120_000),
		models.Employee(full_name="Eve", job_title="Manager", country="UK", salary=130_000),
		models.Employee(full_name="Frank", job_title="Engineer", country="UK", salary=90_000),
	]
	db.add_all(employees)
	db.commit()
	db.close()

	def override_get_db():
		db = Session()
		try:
			yield db
		finally:
			db.close()

	app.dependency_overrides[get_db] = override_get_db
	client = TestClient(app)

	yield client

	app.dependency_overrides.pop(get_db, None)


@pytest.mark.parametrize(
	"country,expected_min,expected_max,expected_avg",
	[
		("India", 80_000, 150_000, (100_000 + 150_000 + 80_000) / 3),
		("USA", 120_000, 120_000, 120_000),
		("UK", 90_000, 130_000, (90_000 + 130_000) / 2),
	],
)
def test_metrics_country_success(seeded_client: TestClient, country, expected_min, expected_max, expected_avg):
	# Act
	res = seeded_client.get("/metrics/country", params={"name": country})

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["country"] == country
	assert data["min"] == expected_min
	assert data["max"] == expected_max
	assert pytest.approx(data["avg"], rel=1e-9) == expected_avg


def test_metrics_country_empty_state_returns_zeros(seeded_client: TestClient):
	# Act: query a country not present
	res = seeded_client.get("/metrics/country", params={"name": "France"})

	# Assert: return zeros for empty state
	assert res.status_code == 200
	data = res.json()
	assert data["country"] == "France"
	assert data["min"] == 0
	assert data["max"] == 0
	assert data["avg"] == 0


@pytest.mark.parametrize(
	"title,expected_avg",
	[
		("Engineer", (100_000 + 150_000 + 120_000 + 90_000) / 4),  # spread across India/USA/UK
		("Analyst", 80_000),
	],
)
def test_metrics_job_title_success(seeded_client: TestClient, title, expected_avg):
	# Act
	res = seeded_client.get("/metrics/job-title", params={"title": title})

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["title"] == title
	assert pytest.approx(data["avg"], rel=1e-9) == expected_avg


def test_metrics_job_title_empty_state_returns_zero(seeded_client: TestClient):
	# Act: title not present
	res = seeded_client.get("/metrics/job-title", params={"title": "Director"})

	# Assert
	assert res.status_code == 200
	data = res.json()
	assert data["title"] == "Director"
	assert data["avg"] == 0

