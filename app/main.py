import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from resume_chatbot import root_agent

APP_NAME = "resume-chatbot"

session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # restrict to your domain in production
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    session_id = str(uuid.uuid4())

    await session_service.create_session(
        app_name=APP_NAME, user_id="visitor", session_id=session_id
    )

    message = types.Content(role="user", parts=[types.Part(text=req.message)])
    reply = ""

    async for event in runner.run_async(
        user_id="visitor",
        session_id=session_id,
        new_message=message,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            reply = event.content.parts[0].text
            break

    if not reply:
        raise HTTPException(status_code=500, detail="Agent returned no response.")

    return ChatResponse(reply=reply)


@app.get("/health")
async def health():
    return {"status": "ok"}
