from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    auth_service_url: str
    user_service_url: str
    course_service_url: str
    redis_url: str
    rate_limit_per_minute: int = 100

    class Config:
        env_file = ".env"

settings = Settings()