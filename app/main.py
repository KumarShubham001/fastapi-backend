from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, Base
from .routers.employees import router as employees_router
from .routers.salaries import router as salaries_router
from .routers.metrics import router as metrics_router


app = FastAPI(
    title="Salary Management API",
    description="FastAPI + SQLAlchemy CRUD for Employees and Salaries",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables at startup (simple approach); for production, use migrations
Base.metadata.create_all(bind=engine)

app.include_router(employees_router, prefix="")
app.include_router(salaries_router, prefix="")
app.include_router(metrics_router, prefix="")