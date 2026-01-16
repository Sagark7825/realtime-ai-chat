from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List
import uuid
from datetime import datetime, timezone
import json
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

# Define Models
class Message(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    text: str
    isAI: bool = False
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MessageCreate(BaseModel):
    username: str
    text: str

# AI Response Generator
async def generate_ai_response(user_message: str) -> str:
    try:
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        chat = LlmChat(
            api_key=api_key,
            session_id="chat-session",
            system_message="You are a helpful, friendly AI assistant in a chat application. Keep responses concise and engaging."
        )
        chat.with_model("openai", "gpt-4o-mini")
        
        message = UserMessage(text=user_message)
        response = await chat.send_message(message)
        return response
    except Exception as e:
        logging.error(f"AI response error: {e}")
        return "I'm having trouble generating a response right now. Please try again!"

# REST API Routes
@api_router.get("/")
async def root():
    return {"message": "Chat API is running"}

@api_router.post("/messages", response_model=Message)
async def create_message(input: MessageCreate):
    message = Message(username=input.username, text=input.text, isAI=False)
    
    # Store in MongoDB
    doc = message.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.messages.insert_one(doc)
    
    return message

@api_router.get("/messages", response_model=List[Message])
async def get_messages():
    messages = await db.messages.find({}, {"_id": 0}).sort("timestamp", 1).to_list(100)
    
    for msg in messages:
        if isinstance(msg['timestamp'], str):
            msg['timestamp'] = datetime.fromisoformat(msg['timestamp'])
    
    return messages

# WebSocket endpoint
@api_router.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Create user message
            user_message = Message(
                username=message_data['username'],
                text=message_data['text'],
                isAI=False
            )
            
            # Store user message in DB
            doc = user_message.model_dump()
            doc['timestamp'] = doc['timestamp'].isoformat()
            await db.messages.insert_one(doc)
            
            # Broadcast user message
            await manager.broadcast({
                "id": user_message.id,
                "username": user_message.username,
                "text": user_message.text,
                "isAI": False,
                "timestamp": user_message.timestamp.isoformat()
            })
            
            # Generate AI response
            ai_response_text = await generate_ai_response(message_data['text'])
            
            ai_message = Message(
                username="AI Assistant",
                text=ai_response_text,
                isAI=True
            )
            
            # Store AI message in DB
            ai_doc = ai_message.model_dump()
            ai_doc['timestamp'] = ai_doc['timestamp'].isoformat()
            await db.messages.insert_one(ai_doc)
            
            # Broadcast AI response
            await manager.broadcast({
                "id": ai_message.id,
                "username": ai_message.username,
                "text": ai_message.text,
                "isAI": True,
                "timestamp": ai_message.timestamp.isoformat()
            })
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()