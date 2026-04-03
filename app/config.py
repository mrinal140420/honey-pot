from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    mongo_uri: str = "mongodb+srv://<username>:<password>@<cluster-url>/?retryWrites=true&w=majority"
    mongo_db_name: str = "honeyshield"
    log_level: str = "INFO"
    allowed_origins: str = "*"
    app_env: str = "development"
    api_key: str = "dev-change-me"
    jwt_secret: str = "dev-jwt-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_audience: str | None = None
    jwt_issuer: str | None = None
    jwt_exp_minutes: int = 480
    auth_admin_username: str = "admin"
    auth_admin_password: str = "admin123"
    auth_admin_password_hash: str | None = None
    auth_admin_password_salt: str = ""
    auth_seed_demo_users: bool = True
    auth_viewer_username: str = "viewer"
    auth_viewer_password: str = "viewer123"
    auth_analyst_username: str = "analyst"
    auth_analyst_password: str = "analyst123"
    auth_operator_username: str = "operator"
    auth_operator_password: str = "operator123"
    max_request_size_bytes: int = 1_048_576
    login_rate_limit_window_seconds: int = 300
    login_rate_limit_max_attempts: int = 8
    login_rate_limit_block_seconds: int = 900
    report_cache_ttl_seconds: int = 1800
    report_cache_max_entries: int = 128
    report_cache_max_artifact_bytes: int = 5_242_880

    # Pagination defaults
    default_page_size: int = 50
    max_page_size: int = 500

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
