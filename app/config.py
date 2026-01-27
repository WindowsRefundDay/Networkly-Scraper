from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings."""
    PROJECT_NAME: str = "Networkly"
    
    # Supabase
    SUPABASE_URL: str
    SUPABASE_KEY: str
    
    # Google Cloud
    GCP_PROJECT: str
    GCP_LOCATION: str
    
    # SearXNG
    SEARXNG_URL: str = "http://localhost:8080"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
