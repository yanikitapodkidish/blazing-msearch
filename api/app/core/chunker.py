def create_optimal_chunks(
    segments: list[dict], 
    target_chars: int = 1500, 
    overlap_chars: int = 200
) -> list[dict]:
    """
    Группирует мелкие сегменты аудио в крупные смысловые чанки для векторной БД.
    Использует алгоритм Sliding Window Overlap для сохранения контекста на стыках.
    """
    chunks = []
    current_chunk_text = ""
    current_chunk_start = None
    current_chunk_end = None

    overlap_buffer = []

    for seg in segments:
        text = seg["text"].strip()
        if not text:
            continue

        if current_chunk_start is None:
            current_chunk_start = seg["start"]

        current_chunk_text += text + " "
        current_chunk_end = seg["end"]
        overlap_buffer.append(seg)

        if len(current_chunk_text) >= target_chars:
            chunks.append({
                "start": current_chunk_start,
                "end": current_chunk_end,
                "text": current_chunk_text.strip()
            })

            overlap_text = ""
            current_chunk_start = None

            for o_seg in reversed(overlap_buffer):
                overlap_text = o_seg["text"] + " " + overlap_text
                current_chunk_start = o_seg["start"]
                if len(overlap_text) >= overlap_chars:
                    break
                    
            current_chunk_text = overlap_text
            overlap_buffer = [s for s in overlap_buffer if s["start"] >= current_chunk_start]

    if current_chunk_text.strip() and len(current_chunk_text.strip()) > 50:
        chunks.append({
            "start": current_chunk_start,
            "end": current_chunk_end,
            "text": current_chunk_text.strip()
        })
        
    return chunks