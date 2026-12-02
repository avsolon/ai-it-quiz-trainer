from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.core.config import BASE_DIR
from app.db.session import Base, engine, SessionLocal
from app.models.models import Question, QuizSession, UserAnswer, Favorite
from app.services.question_bank import load_bank
from app.api.routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        load_bank(db)
    yield

app = FastAPI(
    title="AI & IT Quiz Trainer",
    description="Обучающий квиз-тренажёр по AI и IT",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.get("/health")
def health():
    return {"status": "ok"}
