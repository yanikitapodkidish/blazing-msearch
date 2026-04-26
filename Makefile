# --- Пути сохранения ---
MODELS_DIR := ./api/models

# --- Параметры Embedding модели (E5) ---
HF_EMB_REPO := https://huggingface.co/intfloat/multilingual-e5-base
EMB_MODEL_DIR := $(MODELS_DIR)/intfloat-multilingual-e5-base

# --- Параметры Whisper (Faster-Whisper Large V3 Turbo) ---
HF_WHISPER_REPO := https://huggingface.co/deepdml/faster-whisper-large-v3-turbo-ct2
WHISPER_MODEL_DIR := $(MODELS_DIR)/whisper-turbo

.PHONY: all install_deps download_emb_model download_whisper_model clean_models

all: install_deps download_emb_model download_whisper_model

install_deps:
	sudo apt update && sudo apt install -y git git-lfs
	git lfs install

download_emb_model:
	@echo "=== Скачивание модели эмбеддингов (E5) ==="
	mkdir -p $(MODELS_DIR)
	@if [ ! -d "$(EMB_MODEL_DIR)" ]; then \
		git clone --depth 1 $(HF_EMB_REPO) $(EMB_MODEL_DIR); \
		rm -rf $(EMB_MODEL_DIR)/.git; \
		echo "Модель E5 успешно скачана."; \
	else \
		echo "Модель E5 уже существует в $(EMB_MODEL_DIR). Пропуск."; \
	fi

download_whisper_model:
	@echo "=== Скачивание модели Whisper (Turbo int8) ==="
	mkdir -p $(MODELS_DIR)
	@if [ ! -d "$(WHISPER_MODEL_DIR)" ]; then \
		git clone --depth 1 $(HF_WHISPER_REPO) $(WHISPER_MODEL_DIR); \
		rm -rf $(WHISPER_MODEL_DIR)/.git; \
		echo "Модель Whisper успешно скачана."; \
	else \
		echo "Модель Whisper уже существует в $(WHISPER_MODEL_DIR). Пропуск."; \
	fi

clean_models:
	@echo "Удаление моделей..."
	rm -rf $(EMB_MODEL_DIR)
	rm -rf $(WHISPER_MODEL_DIR)

CERTS_DIR := ./api/app/certs
JWT_PRIVATE_KEY := $(CERTS_DIR)/jwt-private.pem
JWT_PUBLIC_KEY := $(CERTS_DIR)/jwt-public.pem

create_jwt_keys:
	mkdir -p $(CERTS_DIR)
	openssl genrsa -out $(JWT_PRIVATE_KEY) 2048
	openssl rsa -in $(JWT_PRIVATE_KEY) -outform PEM -pubout -out $(JWT_PUBLIC_KEY)

remove_jwt_keys:
	rm -f $(JWT_PRIVATE_KEY) $(JWT_PUBLIC_KEY)
