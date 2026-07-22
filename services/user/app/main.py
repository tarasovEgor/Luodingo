from fastapi import FastAPI
from app.routers import users

app = FastAPI(title="Luodingo User Service")
app.include_router(users.router)