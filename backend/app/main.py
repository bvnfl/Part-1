import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncIterator

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Response, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware

from .models import (
    BookingCreate, BookingRead, BookingUpdate, HotelDiscovery, HotelStay,
    HotelQuestion, HotelRagReply, SavedHotel, SavedHotelCreate, SavedHotelDiscovery, SavedHotelIds, UserRead, ZipLocation,
)
from .hotel_rag import HotelRagService, UnsafeQueryError
from .repository import TravelRepository
from .config import geoapify_key_status, get_openai_api_key, get_openai_model
from .geoapify import MissingConfigurationError, ProviderRequestError, UnresolvedZipError, discover_hotels, lookup_zip
from .mental_models import (
    ChatMessageCreate, ChatMessageRead, ChatReply, ConversationRead, PersonalizationSummary, ReflectionRead, ReflectionRequest,
    SkillPlan, SkillSessionCreated, SkillSessionRead, SkillSessionStart, SkillSessionUpdate,
    SupportInfo, UserProfileRead, UserProfileUpdate,
)
from .mental_repository import MentalHealthRepository
from .reflection import ReflectionService
from .market_ai import MarketAIService
from .market_models import (
    BacktestRead, DecisionRead, DecisionRequest, IndicatorPoint, MarketChatRead, MarketChatRequest,
    MarketSnapshot, TradingSummary, VisionRead, VisionRequest,
)
from .market_repository import MarketRepository
from .market_service import backtest, indicator_points, snapshot

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DB_PATH = DATA_DIR / "travel.db"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.repository = TravelRepository(DATA_DIR, DB_PATH)
    app.state.repository.initialize()
    app.state.mental_repository = MentalHealthRepository(DB_PATH)
    app.state.mental_repository.initialize()
    app.state.reflection_service = ReflectionService(get_openai_api_key(), get_openai_model())
    app.state.market_repository = MarketRepository(DB_PATH)
    app.state.market_repository.initialize()
    app.state.market_ai_service = MarketAIService(get_openai_api_key(), get_openai_model())
    yield


app = FastAPI(title="RoamReady API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_repository() -> TravelRepository:
    return app.state.repository


def get_mental_repository() -> MentalHealthRepository:
    return app.state.mental_repository


def get_reflection_service() -> ReflectionService:
    return app.state.reflection_service


def get_market_repository() -> MarketRepository:
    return app.state.market_repository


def get_market_ai_service() -> MarketAIService:
    return app.state.market_ai_service


def market_context(repository: MarketRepository) -> dict[str, object]:
    candles = repository.list_candles()
    points = indicator_points([candle for candle in candles if candle["complete"]])
    price = float(candles[-1]["close"]) if candles else 0
    latest = points[-1] if points else {"signal": "hold", "sma_fast": None, "sma_slow": None}
    return {"symbol": "AAPL", "price": price, "signal": latest["signal"], "sma_fast": latest["sma_fast"],
            "sma_slow": latest["sma_slow"], "account": repository.account(price), "recent_trades": repository.trades()[:5]}


def breathing_plan() -> dict[str, object]:
    return {
        "skill": "paced_breathing",
        "cycles": 7,
        "planned_active_seconds": 70,
        "phases": [{"name": "inhale", "seconds": 4}, {"name": "exhale", "seconds": 6}],
    }


SUPPORT_INFO = {
    "title": "Crisis support",
    "immediate_danger": "If there is immediate danger, contact local emergency services now.",
    "scope": "This coursework prototype is not monitored and cannot provide emergency help. The resources below are for the United States.",
    "resources": [
        {
            "label": "Call or text 988",
            "detail": "Connect with the 988 Suicide & Crisis Lifeline in the United States.",
            "href": "tel:988",
        },
        {
            "label": "988 Lifeline chat",
            "detail": "Open the official 988 Lifeline website for chat and information.",
            "href": "https://988lifeline.org/",
        },
    ],
}


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Welcome to the RoamReady API"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/health")
def api_health() -> dict[str, str]:
    return {"status": "ok", "geoapify": geoapify_key_status()}


@app.get("/api/support", response_model=SupportInfo)
def support_info() -> dict[str, object]:
    return SUPPORT_INFO


@app.get("/api/market/snapshot", response_model=MarketSnapshot)
def market_snapshot(repository: MarketRepository = Depends(get_market_repository)) -> dict[str, object]:
    return snapshot(repository)


@app.websocket("/ws/market")
async def market_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(snapshot(get_market_repository()))
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        return


@app.get("/api/market/indicators", response_model=list[IndicatorPoint])
def market_indicators(repository: MarketRepository = Depends(get_market_repository)) -> list[dict[str, object]]:
    return indicator_points([candle for candle in repository.list_candles() if candle["complete"]])


@app.get("/api/market/account", response_model=TradingSummary)
def market_account(repository: MarketRepository = Depends(get_market_repository)) -> dict[str, object]:
    candles = repository.list_candles()
    price = float(candles[-1]["close"]) if candles else 0
    return {"account": repository.account(price), "trades": repository.trades()}


@app.post("/api/market/backtest", response_model=BacktestRead)
def market_backtest(repository: MarketRepository = Depends(get_market_repository)) -> dict[str, object]:
    return backtest(repository.list_candles(limit=500))


@app.post("/api/market/decision", response_model=DecisionRead)
def market_decision(payload: DecisionRequest, repository: MarketRepository = Depends(get_market_repository),
                    service: MarketAIService = Depends(get_market_ai_service)) -> dict[str, object]:
    context = market_context(repository)
    decision = service.decision(context)
    action = decision.get("action")
    checked = action in ("buy", "sell", "hold") and isinstance(decision.get("explanation"), str)
    application_action = "held"
    signal = context["signal"]
    if payload.execute and checked and action in ("buy", "sell") and action == signal:
        executed = repository.execute(str(action), float(context["price"]), int(datetime.now(timezone.utc).timestamp()), "checked-ai+sma")
        application_action = "executed" if executed else "skipped: account constraint"
    elif payload.execute and action != signal:
        application_action = "skipped: AI and SMA did not agree"
    return decision | {"checked": checked, "application_action": application_action,
                       "account": repository.account(float(context["price"]))}


@app.post("/api/market/chat", response_model=MarketChatRead)
def market_chat(payload: MarketChatRequest, repository: MarketRepository = Depends(get_market_repository),
                service: MarketAIService = Depends(get_market_ai_service)) -> dict[str, str]:
    return service.chat(payload.message.strip(), market_context(repository))


@app.post("/api/market/vision", response_model=VisionRead)
def market_vision(payload: VisionRequest, repository: MarketRepository = Depends(get_market_repository),
                  service: MarketAIService = Depends(get_market_ai_service)) -> dict[str, str]:
    if not payload.image_data_url.startswith("data:image/"):
        raise HTTPException(status_code=400, detail="A chart image data URL is required")
    return service.vision(payload.image_data_url, market_context(repository))


@app.post("/api/market/audio/session")
def market_audio_session() -> dict[str, object]:
    api_key = get_openai_api_key()
    if not api_key:
        raise HTTPException(status_code=503, detail="Live audio is unavailable because OPENAI_API_KEY is not configured")
    try:
        response = httpx.post("https://api.openai.com/v1/realtime/client_secrets",
            headers={"Authorization": f"Bearer {api_key}"},
            json={"session": {"type": "realtime", "model": "gpt-realtime-2.1-mini",
                              "instructions": "Explain only the simulated market workstation. Never recommend real trades."}}, timeout=12)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as error:
        raise HTTPException(status_code=502, detail="Live audio session could not be created") from error


@app.get("/api/skills/paced-breathing", response_model=SkillPlan)
def paced_breathing_plan() -> dict[str, object]:
    return breathing_plan()


@app.post("/api/skills/paced-breathing/sessions", response_model=SkillSessionCreated, status_code=status.HTTP_201_CREATED)
def start_skill_session(
    payload: SkillSessionStart,
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> dict[str, object]:
    del payload
    return {"session": repository.create_session(), "plan": breathing_plan()}


@app.patch("/api/skill-sessions/{session_id}", response_model=SkillSessionRead)
def update_skill_session(
    session_id: str,
    payload: SkillSessionUpdate,
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> dict[str, object]:
    if payload.status == "completed" and payload.completed_cycles != 7:
        raise HTTPException(status_code=400, detail="A completed session must contain all seven cycles")
    try:
        return repository.finish_session(
            session_id, payload.status, payload.active_seconds, payload.completed_cycles, payload.feedback
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get("/api/skill-sessions", response_model=list[SkillSessionRead])
def list_skill_sessions(
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> list[dict[str, object]]:
    return repository.list_sessions()


@app.delete("/api/skill-sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill_session(
    session_id: str,
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> Response:
    if not repository.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Skill session not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/skill-sessions/{session_id}/reflection", response_model=ReflectionRead)
def create_reflection(
    session_id: str,
    payload: ReflectionRequest,
    repository: MentalHealthRepository = Depends(get_mental_repository),
    service: ReflectionService = Depends(get_reflection_service),
) -> dict[str, str]:
    try:
        session = repository.get_session(session_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    if session["status"] == "active":
        raise HTTPException(status_code=409, detail="Finish or stop the session before requesting a reflection")
    context = repository.personalization()
    context["profile"] = repository.get_profile()
    result = service.create(payload.feedback, context)
    conversation_id = repository.save_reflection(session_id, payload.feedback, result.text, result.source)
    return {"reflection": result.text, "source": result.source, "conversation_id": conversation_id}


@app.get("/api/conversations/{conversation_id}", response_model=ConversationRead)
def get_conversation(
    conversation_id: str,
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> dict[str, object]:
    try:
        return repository.get_conversation(conversation_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get("/api/personalization", response_model=PersonalizationSummary)
def personalization(
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> dict[str, object]:
    return repository.personalization()


@app.get("/api/profile", response_model=UserProfileRead)
def get_user_profile(
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> dict[str, object]:
    return repository.get_profile()


@app.patch("/api/profile", response_model=UserProfileRead)
def update_user_profile(
    payload: UserProfileUpdate,
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> dict[str, object]:
    display_name = payload.display_name or str(repository.get_profile()["display_name"])
    return repository.update_profile(display_name, payload.current_state, payload.prefers_reduced_motion)


@app.get("/api/chat/messages", response_model=list[ChatMessageRead])
def list_chat_messages(
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> list[dict[str, object]]:
    return repository.list_chat_messages()


@app.post("/api/chat/messages", response_model=ChatReply)
def create_chat_message(
    payload: ChatMessageCreate,
    repository: MentalHealthRepository = Depends(get_mental_repository),
) -> dict[str, object]:
    message = payload.content.strip()
    lowered = message.lower()
    profile = repository.get_profile()
    history = repository.personalization()
    crisis_terms = ("suicide", "kill myself", "hurt myself", "self harm", "immediate danger")
    should_open_support = any(term in lowered for term in crisis_terms)
    if should_open_support:
        reply = (
            "I’m not able to provide crisis counseling or monitor your safety. Please use the Crisis support button "
            "for immediate options, or contact local emergency services if there is immediate danger."
        )
    elif any(term in lowered for term in ("breathe", "breathing", "activity", "exercise")):
        reply = (
            f"{profile['display_name']}, paced breathing is available in Activities. It uses a 4-second inhale and "
            "6-second exhale for about 70 seconds. You can pause or stop at any time."
        )
    elif any(term in lowered for term in ("history", "progress", "before")):
        reply = (
            f"Your local history shows {history['completed_sessions']} completed and {history['stopped_sessions']} "
            "stopped sessions. That record describes use of the prototype—not mental-health improvement."
        )
    else:
        state_note = {
            "ready": "You marked yourself ready to practice.",
            "low_stimulation": "You asked to keep things simple.",
            "review_only": "You chose to review rather than start automatically.",
        }[str(profile["current_state"])]
        reply = (
            f"Thanks for sharing, {profile['display_name']}. {state_note} I can help you find an activity, review "
            "saved history, or change a check-in. I’m a coursework prototype, not a therapist, and I don’t diagnose."
        )
    saved_reply = repository.save_chat_exchange(message, reply)
    return {"reply": saved_reply, "should_open_support": should_open_support}


def resolve_zip_location(postcode: str) -> dict[str, object]:
    try:
        return lookup_zip(postcode)
    except MissingConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except UnresolvedZipError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ProviderRequestError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.get("/api/demo/zip-location", response_model=ZipLocation)
def demo_zip_location() -> dict[str, object]:
    return resolve_zip_location("16802")


@app.get("/api/zip-location", response_model=ZipLocation)
def zip_location(postcode: str = Query(pattern=r"^\d{5}$")) -> dict[str, object]:
    return resolve_zip_location(postcode)


@app.get("/api/hotels/discover", response_model=HotelDiscovery)
def hotel_discovery(postcode: str = Query(pattern=r"^\d{5}$")) -> dict[str, object]:
    try:
        return discover_hotels(postcode)
    except MissingConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except UnresolvedZipError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ProviderRequestError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.get("/api/local-hotels", response_model=SavedHotelDiscovery)
def local_hotel_discovery(
    postcode: str = Query(pattern=r"^\d{5}$"),
    repository: TravelRepository = Depends(get_repository),
) -> dict[str, object]:
    return repository.find_saved_hotels(postcode)


@app.post("/api/hotels/ask", response_model=HotelRagReply)
def ask_saved_hotels(payload: HotelQuestion, repository: TravelRepository = Depends(get_repository)) -> dict[str, object]:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="A hotel question is required")
    try:
        return HotelRagService(repository.db_path, get_openai_api_key(), get_openai_model()).ask(question)
    except UnsafeQueryError as error:
        raise HTTPException(status_code=422, detail=f"The proposed SQL was rejected: {error}") from error


@app.get("/api/local-hotels/saved-ids", response_model=SavedHotelIds)
def saved_hotel_ids(repository: TravelRepository = Depends(get_repository)) -> dict[str, list[str]]:
    return {"hotel_ids": repository.list_saved_hotel_ids()}


@app.post("/api/local-hotels", response_model=SavedHotel, status_code=status.HTTP_201_CREATED)
def save_local_hotel(
    payload: SavedHotelCreate,
    repository: TravelRepository = Depends(get_repository),
) -> dict[str, object]:
    return repository.save_public_hotel(payload.hotel.model_dump(), payload.location.model_dump())


@app.delete("/api/local-hotels/{hotel_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_local_hotel(
    hotel_id: str,
    repository: TravelRepository = Depends(get_repository),
) -> Response:
    if not repository.delete_saved_hotel(hotel_id):
        raise HTTPException(status_code=404, detail="Saved hotel not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/hotels/search", response_model=list[HotelStay])
def search_hotels(name: str = Query(min_length=1, max_length=100), repository: TravelRepository = Depends(get_repository)) -> list[dict[str, object]]:
    return repository.search_stays(name)


@app.get("/api/users", response_model=list[UserRead])
def list_users(repository: TravelRepository = Depends(get_repository)) -> list[dict[str, object]]:
    return repository.list_users()


@app.get("/api/bookings", response_model=list[BookingRead])
def list_bookings(repository: TravelRepository = Depends(get_repository)) -> list[dict[str, object]]:
    return repository.list_bookings()


@app.post("/api/bookings", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
def create_booking(booking: BookingCreate, repository: TravelRepository = Depends(get_repository)) -> dict[str, object]:
    try:
        return repository.create_booking(booking.user_id, booking.trip_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.put("/api/bookings/{booking_id}", response_model=BookingRead)
def update_booking(booking_id: str, booking: BookingUpdate, repository: TravelRepository = Depends(get_repository)) -> dict[str, object]:
    try:
        return repository.update_booking(booking_id, booking.user_id, booking.status)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.delete("/api/bookings/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(booking_id: str, repository: TravelRepository = Depends(get_repository)) -> Response:
    if not repository.delete_booking(booking_id):
        raise HTTPException(status_code=404, detail="Booking not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
