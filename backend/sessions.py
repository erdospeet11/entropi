import json
from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, model_validator

from schemas import GameState, StateDelta, TurnPayload, apply_turn

Completion = Callable[[GameState, str], TurnPayload | object]

GENRE_DIR = Path(__file__).resolve().parent.parent / "prompts" / "genres"


class GenreBrief(BaseModel):
    id: str
    name: str
    tone_guidelines: str
    required_elements: list[str]
    forbidden_elements: list[str]
    typical_settings: list[str]
    protagonist_archetypes: list[str]


def genre_label(genre_id: str) -> str:
    return genre_id.replace("_", " ").capitalize()


def load_genres() -> dict[str, GenreBrief]:
    briefs: dict[str, GenreBrief] = {}
    for path in sorted(GENRE_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        genre_id = path.stem
        briefs[genre_id] = GenreBrief(
            id=genre_id,
            name=genre_label(genre_id),
            tone_guidelines=data["tone_guidelines"],
            required_elements=list(data["must_include"]["required_elements"]),
            forbidden_elements=list(data["must_include"]["forbidden_elements"]),
            typical_settings=list(data["typical_settings"]),
            protagonist_archetypes=list(data["protagonist_archetypes"]),
        )
    return briefs


GENRES = load_genres()


def list_genres() -> list[GenreBrief]:
    return list(GENRES.values())


def genre_brief(genre_id: str) -> GenreBrief:
    try:
        return GENRES[genre_id]
    except KeyError:
        raise KeyError(genre_id) from None


class StoredSession(BaseModel):
    state: GameState
    choices: list[str]
    genre: str | None = None


SESSIONS: dict[str, StoredSession] = {}


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    genre: str | None = None
    payload: TurnPayload | None = None


class SessionStart(BaseModel):
    id: str
    payload: TurnPayload
    state: GameState
    genre: str | None = None
    brief: GenreBrief | None = None


class TurnInput(BaseModel):
    """A player line or a choice index. Exactly one of them."""

    model_config = ConfigDict(extra="forbid")

    text: str | None = None
    choice: int | None = None
    narration: str | None = None
    summary: str | None = None
    payload: TurnPayload | None = None

    @model_validator(mode="after")
    def one_action(self) -> "TurnInput":
        text = self.text.strip() if self.text is not None else ""
        has_text = bool(text)
        has_choice = self.choice is not None
        if has_text == has_choice:
            raise ValueError("Send a player line or a choice index.")
        if self.choice is not None and self.choice < 0:
            raise ValueError("Choice index must be zero or greater.")
        self.text = text or None
        if self.narration is not None:
            narration = self.narration.strip()
            if not narration:
                raise ValueError("Narration must not be blank.")
            self.narration = narration
        if self.summary is not None:
            summary = self.summary.strip()
            if not summary:
                raise ValueError("Summary must not be blank.")
            self.summary = summary
        return self


class TurnResult(BaseModel):
    payload: TurnPayload
    state: GameState


def opening_payload(brief: GenreBrief | None = None) -> TurnPayload:
    if brief is None:
        narration = (
            "You woke up in the forest. A raven watched from a branch. "
            "You found a path heading north."
        )
        choices = ["Follow the path north", "Look around the clearing"]
    else:
        setting = brief.typical_settings[0]
        archetype = brief.protagonist_archetypes[0]
        narration = f"{archetype}. The opening scene is set in {setting}."
        choices = ["Look around", "Move on"]
    return TurnPayload(
        narration=narration,
        choices=choices,
        state_delta=StateDelta(
            health=0,
            hunger=0,
            location=None,
            add_items=[],
            remove_items=[],
        ),
        visual_key="forest_clearing",
    )


def starting_state(brief: GenreBrief | None = None) -> GameState:
    location = brief.typical_settings[0] if brief is not None else "Forest clearing"
    return GameState(
        name="Wanderer",
        health=10,
        health_max=10,
        hunger=3,
        hunger_max=10,
        location=location,
        inventory=["Rusty sword", "Heal potion"],
        timeline=[],
        visual_key="forest_clearing",
    )


def create_session(
    genre: str | None = None,
    payload: TurnPayload | None = None,
) -> SessionStart:
    brief = genre_brief(genre) if genre else None
    opening = payload if payload is not None else opening_payload(brief)
    state = apply_turn(starting_state(brief), opening)
    session_id = str(uuid4())
    SESSIONS[session_id] = StoredSession(
        state=state,
        choices=list(opening.choices),
        genre=brief.id if brief is not None else None,
    )
    return SessionStart(
        id=session_id,
        payload=opening,
        state=state,
        genre=brief.id if brief is not None else None,
        brief=brief,
    )


def complete_turn(state: GameState, action: str) -> TurnPayload:
    """Stand-in reply for a turn that did not bring its own payload."""

    heading_north = action.casefold() == "follow the path north"
    sentence = action[0].lower() + action[1:]
    if not sentence.endswith("."):
        sentence = f"{sentence}."
    return TurnPayload(
        narration=f"You {sentence}",
        choices=["Continue", "Wait"],
        state_delta=StateDelta(
            health=0,
            hunger=1,
            location="North path" if heading_north else None,
            add_items=[],
            remove_items=[],
        ),
        visual_key="forest_path" if heading_north else None,
    )


completion: Completion = complete_turn


def action_from(choices: list[str], turn: TurnInput) -> str:
    if turn.choice is not None:
        try:
            return choices[turn.choice]
        except IndexError:
            raise IndexError("Choice index is out of range.") from None
    assert turn.text is not None
    return turn.text


def take_turn(session_id: str, turn: TurnInput) -> TurnResult:
    stored = SESSIONS.get(session_id)
    if stored is None:
        raise KeyError(session_id)
    action = action_from(stored.choices, turn)
    if turn.payload is not None:
        payload = turn.payload
    else:
        payload = TurnPayload.model_validate(completion(stored.state, action))
        if turn.narration is not None:
            payload = payload.model_copy(update={"narration": turn.narration})
    state = apply_turn(stored.state, payload)
    entry = turn.summary if turn.summary is not None else payload.narration
    state = state.model_copy(update={"timeline": [*state.timeline, entry]})
    SESSIONS[session_id] = StoredSession(state=state, choices=list(payload.choices))
    return TurnResult(payload=payload, state=state)
