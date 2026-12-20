from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from sessions import (
    GenreBrief,
    SessionCreate,
    SessionStart,
    TurnInput,
    TurnResult,
    create_session,
    list_genres,
    take_turn,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/genres")
def get_genres() -> list[GenreBrief]:
    return list_genres()


@app.post("/sessions", status_code=201)
def start_session(body: SessionCreate | None = Body(default=None)) -> SessionStart:
    genre = body.genre if body is not None else None
    payload = body.payload if body is not None else None
    try:
        return create_session(genre=genre, payload=payload)
    except KeyError:
        raise HTTPException(status_code=422, detail="Unknown genre.") from None


@app.post("/sessions/{id}/turns")
def post_turn(id: str, turn: TurnInput) -> TurnResult:
    try:
        return take_turn(id, turn)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None
    except IndexError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
