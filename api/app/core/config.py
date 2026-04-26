import os
from pathlib import Path
from dotenv import load_dotenv
import msgspec

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(BASE_DIR / ".env")


class ApiSettings(msgspec.Struct):
    tz: str
    host_ip: str
    port_api: int
    uploads_dir: str = "uploads"
    transcriptions_dir: str = "transcriptions"

    @property
    def absolute_uploads_dir(self) -> Path:
        path = BASE_DIR / self.uploads_dir
        path.mkdir(parents=True, exist_ok=True)
        return path


class DbSettings(msgspec.Struct):
    user: str
    password: str
    db: str
    host: str
    port: int

    @property
    def dsn(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"


class MLSettings(msgspec.Struct):
    whisper_model_path: Path
    embedding_model_path: Path
    whisper_cpu_threads: int
    whisper_num_workers: int
    embed_cpu_threads: int
    embed_pool_workers: int


class AuthJWT(msgspec.Struct):
    private_key_path: Path
    public_key_path: Path
    algorithm: str
    expire_minutes: int


class Settings(msgspec.Struct):
    api: ApiSettings
    db: DbSettings
    ml: MLSettings
    auth: AuthJWT


def load_settings() -> Settings:
    return Settings(
        api=ApiSettings(
            tz=os.environ["TZ"],
            host_ip=os.environ["HOST_IP"],
            port_api=int(os.environ["PORT_API"]),
            uploads_dir=os.environ["UPLOADS_DIR"],
            transcriptions_dir=os.environ["TRANSCRIPTIONS_DIR"]
        ),
        db=DbSettings(
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            db=os.environ["POSTGRES_DB"],
            host=os.environ["POSTGRES_HOST"],
            port=int(os.environ["POSTGRES_PORT"])
        ),
        ml=MLSettings(
            whisper_model_path=BASE_DIR / os.environ["WHISPER_MODEL_PATH"],
            embedding_model_path=BASE_DIR / os.environ["EMBEDDING_MODEL_PATH"],
            whisper_cpu_threads=int(os.environ.get("WHISPER_CPU_THREADS", 6)),
            whisper_num_workers=int(os.environ.get("WHISPER_NUM_WORKERS", 1)),
            embed_cpu_threads=int(os.environ.get("EMBED_CPU_THREADS", 2)),
            embed_pool_workers=int(os.environ.get("EMBED_POOL_WORKERS", 4))
        ),
        auth=AuthJWT(
            private_key_path=BASE_DIR / os.environ["JWT_PRIVATE_KEY_PATH"],
            public_key_path=BASE_DIR / os.environ["JWT_PUBLIC_KEY_PATH"],
            algorithm=os.environ["JWT_ALGORITHM"],
            expire_minutes=int(os.environ["JWT_EXPIRE_MINUTES"])
        )
    )


settings = load_settings()