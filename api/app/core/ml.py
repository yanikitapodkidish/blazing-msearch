import os
import time
import asyncio
import threading
from typing import Callable
from concurrent.futures import ThreadPoolExecutor
from faster_whisper import WhisperModel
from sentence_transformers import SentenceTransformer
import logging

from app.core.config import settings

# --- ДИНАМИЧЕСКИЕ ПРАВИЛА РАСПРЕДЕЛЕНИЯ ПРОЦЕССОРА ---
# Жестко ограничиваем C++ библиотеки под капотом Whisper
os.environ["OMP_NUM_THREADS"] = str(settings.ml.whisper_cpu_threads)
os.environ["MKL_NUM_THREADS"] = str(settings.ml.whisper_cpu_threads)
os.environ["OPENBLAS_NUM_THREADS"] = str(settings.ml.whisper_cpu_threads)

# --- ПОЛНЫЙ ОФФЛАЙН РЕЖИМ ---
os.environ["HF_HUB_OFFLINE"] = "1"


class MLService:
    def __init__(self):
        self.whisper: WhisperModel | None = None
        self.embedder: SentenceTransformer | None = None
        self.whisper_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="whisper")  # TODO: Избавиться от магического числа
        self.embed_pool = ThreadPoolExecutor(max_workers=settings.ml.embed_pool_workers, thread_name_prefix="embed")

    def load_models(self):
        """Вызывается в lifespan Litestar при старте сервера"""
        logging.info("Инициализация Whisper (CPU int8, 6 threads)...")
        self.whisper = WhisperModel(
            model_size_or_path=str(settings.ml.whisper_model_path),
            device="cpu",
            compute_type="int8",
            cpu_threads=settings.ml.whisper_cpu_threads,
            num_workers=settings.ml.whisper_num_workers,
            local_files_only=True
        )
        
        logging.info("Инициализация E5 Embedder...")
        import torch
        torch.set_num_threads(settings.ml.embed_cpu_threads)
        self.embedder = SentenceTransformer(str(settings.ml.embedding_model_path), local_files_only=True)
        logging.info("ML модели загружены и готовы к бою!")

    async def transcribe(self, file_path: str, cancel_event: threading.Event, on_start=None, on_progress: Callable[[int, int], None] = None):
        """
        Асинхронная обертка для Whisper. 
        Возвращает список сегментов, не блокируя uvloop.
        """
        loop = asyncio.get_running_loop()
        
        def _run_whisper():
            if on_start:
                asyncio.run_coroutine_threadsafe(on_start(), loop)
            
            start_time = time.time()

            segments_generator, info = self.whisper.transcribe(
                file_path, 
                language="ru", 
                beam_size=1, 
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500)
            )

            result_segments = []
            total_duration = info.duration # Длина аудио в секундах
            last_percent = 0

            # Перебор генератора сегментов по мере готовности
            for segment in segments_generator:
                # Проверка на флаг отмены
                if cancel_event.is_set():
                    raise InterruptedError("Транскрибация отменена пользователем")

                # Считаем прогресс
                if total_duration > 0:
                    current_percent = int((segment.end / total_duration) * 100)
                    
                    if current_percent > last_percent:
                        elapsed_seconds = time.time() - start_time
                        if current_percent > 0:
                            eta_seconds = int((elapsed_seconds / current_percent) * (100 - current_percent))
                        else:
                            eta_seconds = 0

                        if on_progress:
                            loop.call_soon_threadsafe(on_progress, current_percent, eta_seconds)
                            
                        last_percent = current_percent

                result_segments.append({
                    "start": round(segment.start, 3),
                    "end":   round(segment.end, 3),
                    "text":  segment.text.strip()
                })

            return result_segments

        return await loop.run_in_executor(self.whisper_pool, _run_whisper)

    async def get_embedding(
        self,
        text: str | list[str],
        is_query: bool = False
    ) -> list[float] | list[list[float]]:
        """
        Одиночный или батчевый инференс.
        E5 требует префиксы: 'query: ' для поиска, 'passage: ' для индексации.
        """
        loop = asyncio.get_running_loop()
        prefix = "query: " if is_query else "passage: "

        def _run_embed():
            if isinstance(text, list):
                texts_with_prefix = [f"{prefix}{t}" for t in text]
            else:
                texts_with_prefix = f"{prefix}{text}"

            result = self.embedder.encode(texts_with_prefix)
            # encode([...]) → ndarray (N, 768) → list[list[float]]
            # encode("...") → ndarray (768,)   → list[float]
            return result.tolist()

        return await loop.run_in_executor(self.embed_pool, _run_embed)

    def shutdown(self):
        """Корректное завершение работы пулов"""
        self.whisper_pool.shutdown(wait=True)
        self.embed_pool.shutdown(wait=True)


ml_service = MLService()