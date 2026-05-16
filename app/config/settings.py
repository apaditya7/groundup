from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "IoT Log Analytics API"
    app_version: str = "1.0.0"
    port: int = 10000
    max_file_size_mb: int = 50
    anomaly_z_threshold: float = 3.0

    class Config:
        env_file = ".env"


settings = Settings()
