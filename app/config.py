from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
from pydantic import Field, AliasChoices

class Settings(BaseSettings):
    """Application settings."""
    PROJECT_NAME: str = "Networkly"
    
    # Supabase
    SUPABASE_URL: Optional[str] = None
    # Support both old and new naming
    SUPABASE_KEY: Optional[str] = Field(default=None, validation_alias=AliasChoices('SUPABASE_KEY', 'SUPABASE_SERVICE_ROLE_KEY', 'SUPABASE_SECRET_KEY'))
    
    # Google Cloud
    GCP_PROJECT: Optional[str] = Field(default=None, validation_alias=AliasChoices('GCP_PROJECT', 'GCP_PROJECT_ID', 'VERTEX_PROJECT_ID'))
    GCP_LOCATION: str = Field(default="us-central1", validation_alias=AliasChoices('GCP_LOCATION', 'VERTEX_LOCATION'))
    
    # Models
    GEMINI_FLASH_MODEL: str = "gemini-2.5-flash-002"
    EMBEDDING_MODEL: str = "text-embedding-004"
    
    # SearXNG
    SEARXNG_URL: str = "http://localhost:8080"
    
    # Security
    DISCOVERY_API_TOKEN: Optional[str] = None
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
