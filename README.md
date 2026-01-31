Create and activate a virtual environment.
Windows (PowerShell)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000


macOS/Linux
python3 -m venv .venv
source .venv/bin/activate

Install dependencies from requirements.txt:
pip install -r requirements.txt

Start the server from the workspace root (it loads the ASGI app from main.py)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000


Open the API docs at http://127.0.0.1:8000/docs.


Run tests:

From the terminal:
pytest

