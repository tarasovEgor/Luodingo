from fastapi import FastAPI
from app.routers import auth

app = FastAPI(title="Luodingo Auth Service")
app.include_router(auth.router)