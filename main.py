from fastapi import FastAPI, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware  # <-- Connection security ke liye zaroori import
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import Dict, List
import models
import schemas
import utils
from database import engine, get_db

# Automatically database tables generate karega
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ClickMeet Pro Engine",
    version="1.0.0",
    description="Enterprise-grade, real-time video conferencing backend architecture."
)

# ================= CORS CONFIGURATION (FRONTEND CONNECTIVITY) =================
# Isse hamara Next.js/React frontend bina kisi restriction ke APIs call kar sakega
origins = [
    "http://localhost:3000",  # Default Next.js port
    "http://localhost:5173",  # Default Vite/React port
    "*",                      # Production/Global testing ke liye temporary allow all
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "project": "ClickMeet",
        "developer_signature": "© Talal Ashraf"
    }

# ================= AUTHENTICATION SYSTEMS =================

@app.post("/signup", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def signup(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    db_username = db.query(models.User).filter(models.User.username == user.username).first()
    if db_username:
        raise HTTPException(status_code=400, detail="Username already taken")

    hashed_pwd = utils.hash_password(user.password)
    new_user = models.User(username=user.username, email=user.email, hashed_password=hashed_pwd)
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not utils.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = utils.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


# ================= MEETING OPERATIONS CORE =================

@app.post("/meetings/create", response_model=schemas.MeetingResponse, status_code=status.HTTP_201_CREATED)
def create_meeting(meeting: schemas.MeetingCreate, host_id: int, db: Session = Depends(get_db)):
    db_meeting = db.query(models.MeetingSession).filter(models.MeetingSession.meeting_id == meeting.meeting_id).first()
    if db_meeting:
        raise HTTPException(status_code=400, detail="Meeting ID already exists")
    
    new_meeting = models.MeetingSession(meeting_id=meeting.meeting_id, host_id=host_id)
    db.add(new_meeting)
    db.commit()
    db.refresh(new_meeting)
    return new_meeting


# ================= WEBSOCKET REAL-TIME ARCHITECTURE =================

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, meeting_id: str):
        await websocket.accept()
        if meeting_id not in self.active_connections:
            self.active_connections[meeting_id] = []
        self.active_connections[meeting_id].append(websocket)

    def disconnect(self, websocket: WebSocket, meeting_id: str):
        if meeting_id in self.active_connections:
            self.active_connections[meeting_id].remove(websocket)
            if not self.active_connections[meeting_id]:
                del self.active_connections[meeting_id]

    async def broadcast(self, message: str, meeting_id: str, sender_ws: WebSocket):
        if meeting_id in self.active_connections:
            for connection in self.active_connections[meeting_id]:
                if connection != sender_ws:
                    await connection.send_text(message)

manager = ConnectionManager()

@app.websocket("/ws/meeting/{meeting_id}")
async def websocket_endpoint(websocket: WebSocket, meeting_id: str):
    await manager.connect(websocket, meeting_id)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(data, meeting_id, sender_ws=websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket, meeting_id)