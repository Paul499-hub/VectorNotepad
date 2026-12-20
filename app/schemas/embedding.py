from pydantic import BaseModel, Field

# Function output schemas
class F_EmbedTextOut(BaseModel):
    status: str
    vector: list[float]
    vector_size: int
    chunk_index: int | None = None
    char_start: int | None = None
    char_end: int | None = None
