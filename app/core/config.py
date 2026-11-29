from pathlib import Path

from pydantic import Field, PostgresDsn, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_ROOT = Path(__file__).resolve().parents[2]


class EnvSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(APP_ROOT / ".env",),
        env_file_encoding="utf-8",
        extra="ignore",
    )


class AppSettings(EnvSettings):
    name: str = Field(alias="APP_NAME", default="智能医疗预约诊疗系统")
    host: str = Field(alias="APP_HOST", default="0.0.0.0")
    port: int = Field(alias="APP_PORT", default=8000)
    debug: bool = Field(alias="APP_DEBUG", default=False)
    cors_origins: str = Field(alias="CORS_ORIGINS", default="http://localhost:5273")

    @computed_field
    @property
    def origins(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


class DatabaseSettings(EnvSettings):
    host: str = Field(alias="DB_HOST", default="localhost")
    port: int = Field(alias="DB_PORT", default=5432)
    name: str = Field(alias="DB_NAME", default="imcs")
    user: str = Field(alias="DB_USER", default="imcs")
    password: str = Field(alias="DB_PASSWORD", default="")
    pool_size: int = Field(alias="DB_POOL_SIZE", default=5)
    max_overflow: int = Field(alias="DB_MAX_OVERFLOW", default=10)

    def _build(self, scheme: str) -> str:
        return PostgresDsn.build(
            scheme=scheme,
            host=self.host,
            port=self.port,
            username=self.user,
            password=self.password,
            path=self.name,
        ).encoded_string()

    @computed_field
    @property
    def url(self) -> str:
        return self._build(scheme="postgresql+asyncpg")

    @computed_field
    @property
    def checkpoint_url(self) -> str:
        return self._build(scheme="postgresql")


class RedisSettings(EnvSettings):
    host: str = Field(alias="REDIS_HOST", default="localhost")
    port: int = Field(alias="REDIS_PORT", default=6379)
    db: int = Field(alias="REDIS_DB", default=0)
    password: str = Field(alias="REDIS_PASSWORD", default="")

    @computed_field
    @property
    def url(self) -> str:
        auth = f":{self.password}@" if self.password else ""
        return f"redis://{auth}{self.host}:{self.port}/{self.db}"


class CelerySettings(EnvSettings):
    task_always_eager: bool = Field(alias="CELERY_TASK_ALWAYS_EAGER", default=False)


class LoggingSettings(EnvSettings):
    level: str = Field(alias="LOGGING_LEVEL", default="INFO")


class JwtSettings(EnvSettings):
    secret_key: str = Field(alias="JWT_SECRET_KEY", default="imcs-dev-secret")
    algorithm: str = Field(alias="JWT_ALGORITHM", default="HS256")
    expire_minutes: int = Field(alias="JWT_EXPIRE_MINUTES", default=1440)


class LLMSettings(EnvSettings):
    """DeepSeek 为主模型，通义千问作为降级备选。"""

    api_key: str = Field(alias="DEEPSEEK_API_KEY", default="")
    chat_model: str = Field(alias="CHAT_MODEL", default="deepseek-chat")
    timeout: int = Field(alias="LLM_TIMEOUT", default=60)
    max_retries: int = Field(alias="LLM_MAX_RETRIES", default=2)
    daily_token_budget: int = Field(alias="LLM_DAILY_TOKEN_BUDGET", default=200000)

    fallback_api_key: str = Field(alias="DASHSCOPE_API_KEY", default="")
    fallback_base_url: str = Field(alias="DASHSCOPE_BASE_URL", default="")
    fallback_model: str = Field(alias="DASHSCOPE_MODEL", default="qwen-plus")


class EmbeddingSettings(EnvSettings):
    model: str = Field(alias="EMBEDDING_MODEL", default="qwen3-embedding:0.6b")
    dim: int = Field(alias="EMBEDDING_DIM", default=1024)
    base_url: str = Field(alias="OLLAMA_BASE_URL", default="http://localhost:11434")


class MilvusSettings(EnvSettings):
    host: str = Field(alias="MILVUS_HOST", default="127.0.0.1")
    port: int = Field(alias="MILVUS_PORT", default=19530)
    collection: str = Field(alias="MILVUS_COLLECTION", default="medical_kb")

    @computed_field
    @property
    def uri(self) -> str:
        return f"http://{self.host}:{self.port}"


class RAGSettings(EnvSettings):
    top_k: int = Field(alias="RAG_TOP_K", default=5)
    fetch_k: int = Field(alias="RAG_FETCH_K", default=10)
    rerank_model: str = Field(alias="RAG_RERANK_MODEL", default="gte-rerank-v2")


class Settings(BaseSettings):
    app: AppSettings = Field(default_factory=AppSettings)
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    celery: CelerySettings = Field(default_factory=CelerySettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    jwt: JwtSettings = Field(default_factory=JwtSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    embedding: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
    milvus: MilvusSettings = Field(default_factory=MilvusSettings)
    rag: RAGSettings = Field(default_factory=RAGSettings)


settings = Settings()
