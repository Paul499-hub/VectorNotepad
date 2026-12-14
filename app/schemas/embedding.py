from pydantic import BaseModel, Field

# Router input schemas
class IN_TextEmbedRequest(BaseModel):
    text: str

class IN_SimilaritySearchRequest(BaseModel):
    text: str
    point_limit: int = Field(gt=0, lt=99999)
    note_limit: int | None = Field(default=None, gt=0, lt=99999)
    rerank: bool = True


class IN_FTS_BM25_SearchRequest(BaseModel):
    text: str


class IN_UpdateRequest(BaseModel):
    id: int = Field(gt=0, lt=99999)
    text: str

# Function output schemas
class F_EmbedTextOut(BaseModel):
    status: str
    vector: list[float]
    vector_size: int
    chunk_index: int | None = None
    char_start: int | None = None
    char_end: int | None = None
