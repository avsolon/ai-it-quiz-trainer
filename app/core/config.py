from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_FILE = BASE_DIR / "data" / "questions.json"
DATABASE_URL = f"sqlite:///{(BASE_DIR / 'quiz.db').as_posix()}"
