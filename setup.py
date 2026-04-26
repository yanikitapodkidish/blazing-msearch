import os
import subprocess
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

# --- Конфигурация путей ---
BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / "api" / "models"
CERTS_DIR = BASE_DIR / "api" / "app" / "certs"

JWT_PRIVATE_KEY = CERTS_DIR / "jwt-private.pem"
JWT_PUBLIC_KEY = CERTS_DIR / "jwt-public.pem"

# --- Конфигурация репозиториев (HuggingFace) ---
HF_EMB_REPO = "intfloat/multilingual-e5-base"
HF_WHISPER_REPO = "deepdml/faster-whisper-large-v3-turbo-ct2"

def generate_jwt_keys():
    """Кроссплатформенная генерация RSA ключей 2048 бит в формате PEM."""
    print("=== Генерация JWT ключей (RSA 2048) ===")
    CERTS_DIR.mkdir(parents=True, exist_ok=True)
    
    if JWT_PRIVATE_KEY.exists() and JWT_PUBLIC_KEY.exists():
        print(f"Ключи уже существуют в {CERTS_DIR}. Пропуск.")
        return

    # Генерируем приватный ключ
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    
    # Сохраняем приватный ключ
    with open(JWT_PRIVATE_KEY, "wb") as f:
        f.write(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))
        
    # Сохраняем публичный ключ
    public_key = private_key.public_key()
    with open(JWT_PUBLIC_KEY, "wb") as f:
        f.write(public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ))
        
    print(f"Ключи успешно созданы в {CERTS_DIR}")

def download_huggingface_model(repo_id: str, local_dir: Path):
    """Скачивание модели через официальный CLI (работает на Windows/Linux/Mac)."""
    print(f"=== Скачивание модели {repo_id} ===")
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    
    if local_dir.exists() and any(local_dir.iterdir()):
        print(f"Модель уже существует в {local_dir}. Пропуск.")
        return

    # Вызов huggingface-cli
    try:
        subprocess.run([
            "huggingface-cli", "download", 
            repo_id, 
            "--local-dir", str(local_dir)
        ], check=True)
        print(f"Модель {repo_id} успешно скачана.\n")
    except subprocess.CalledProcessError as e:
        print(f"Ошибка при скачивании модели: {e}")
        print("Убедитесь, что установлен пакет: pip install -U huggingface_hub[cli]")
        exit(1)

def main():
    print("Инициализация окружения MediaSearch Blazing...\n")
    
    # 1. Генерация ключей авторизации
    generate_jwt_keys()
    print("-" * 40)
    
    # 2. Скачивание E5 Embedder
    download_huggingface_model(HF_EMB_REPO, MODELS_DIR / "intfloat-multilingual-e5-base")
    print("-" * 40)
    
    # 3. Скачивание Whisper Turbo
    download_huggingface_model(HF_WHISPER_REPO, MODELS_DIR / "whisper-turbo")
    
    print("\nОкружение успешно настроено! Теперь можно запускать docker-compose up -d")

if __name__ == "__main__":
    main()