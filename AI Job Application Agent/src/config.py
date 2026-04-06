import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Literal

class Settings(BaseSettings):
    """Application configuration from environment variables"""
    
    # OpenAI
    openai_api_key: str
    openai_model: str = "gpt-4"
    
    # Database
    database_url: str = "sqlite:///./job_agent.db"
    
    # Browser
    browser_type: Literal["chromium", "firefox", "webkit"] = "chromium"
    browserless_url: str = "http://localhost:3000"
    headless_mode: bool = False
    browser_timeout: int = 60000  # milliseconds
    
    # Agent
    hitl_timeout: int = 30  # seconds
    log_level: str = "INFO"
    debug_mode: bool = False
    
    # Demo
    demo_candidate_id: str = "demo_user"
    demo_resume_path: str = "./demo/demo_resume.pdf"
    
    # Redis (optional, for distributed queue)
    redis_url: str = "redis://localhost:6379"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"
DEMO_DIR = PROJECT_ROOT / "demo"
DATA_DIR = PROJECT_ROOT / "data"

# Create directories if they don't exist
for directory in [LOGS_DIR, DEMO_DIR, DATA_DIR]:
    directory.mkdir(exist_ok=True)