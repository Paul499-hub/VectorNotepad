from app.ai_models.model_registry import embedding_model
from app.schemas.embedding import F_EmbedTextOut
from app.core.config import settings
from collections.abc import Iterator

class EmbeddingService:
    def __init__(self):
        self.tokenizer = embedding_model.tokenizer
        self.passage_prefix = "passage: " if settings.embedding_model == "intfloat/e5-large-v2" else ""
        # encode() adds special tokens to each chunk
        self.num_special_tokens = self.tokenizer.num_special_tokens_to_add(pair=False)
        self.chunk_limit = min(
            128,
            embedding_model.max_seq_length - self.num_special_tokens
        )
        prefix_tokens = self.tokenizer(
            self.passage_prefix, truncation=False, add_special_tokens=False
        )["input_ids"]
        self.chunk_overlap = min(32, self.chunk_limit - len(prefix_tokens) - 1)
        self._validate_chunk_overlap(self.chunk_overlap, self.chunk_limit, len(prefix_tokens))


    def embed_text(self, text:str, prompt_name: str | None = None) -> F_EmbedTextOut:
        vector = embedding_model.encode(text, prompt_name=prompt_name)
        return F_EmbedTextOut.model_validate({
            "status": "ok",
            "vector": vector.tolist(), # NumPy array -> list
            "vector_size": len(vector),
        })

    def update_chunk_limit(self, chunk_limit: int) -> int:
        max_limit = embedding_model.max_seq_length - self.num_special_tokens
        clipped = min(chunk_limit, max_limit)
        prefix_tokens = self.tokenizer(
            self.passage_prefix, truncation=False, add_special_tokens=False
        )["input_ids"]
        if not 0 <= self.chunk_overlap < clipped - len(prefix_tokens):
            raise ValueError("Chunk limit must fit the prefix and leave room beyond the overlap")
        self.chunk_limit = clipped
        return clipped

    def update_chunk_overlap(self, chunk_overlap: int) -> int:
        prefix_tokens = self.tokenizer(
            self.passage_prefix, truncation=False, add_special_tokens=False
        )["input_ids"]
        self._validate_chunk_overlap(chunk_overlap, self.chunk_limit, len(prefix_tokens))
        self.chunk_overlap = chunk_overlap
        return chunk_overlap

    def _validate_chunk_overlap(self, chunk_overlap: int, chunk_limit: int, prefix_token_count: int) -> None:
        if not 0 <= chunk_overlap < chunk_limit - prefix_token_count:
            raise ValueError("Chunk overlap must be smaller than the token budget")

    def embed_text_chunks(self, text:str, prefix: str = "") -> Iterator[F_EmbedTextOut]:
        """### Yield embedded token chunks with overlap, prefix and special tokens accounted for"""
        p_tokens = embedding_model.tokenizer(prefix, truncation=False, add_special_tokens=False)["input_ids"]
        encoded = embedding_model.tokenizer(
            text,
            truncation=False,
            add_special_tokens=False,
            return_offsets_mapping=True,
        )
        tokens = encoded["input_ids"]
        offsets = encoded["offset_mapping"]
        ttl = len(tokens) # Tokenized text length (full note)
        ptl = len(p_tokens) # Prefix token len
        # Validate chunk overlap
        chunk_overlap = self.chunk_overlap
        chunk_limit = self.chunk_limit
        self._validate_chunk_overlap(chunk_overlap, chunk_limit, ptl)
        # For loop through token in windows of chunk limit len, embed each one and yield
        if ttl + ptl > chunk_limit:
            chunk_count = 0
            step = chunk_limit - chunk_overlap - ptl 
            while True:
                chunk_count += 1
                # Define window limits
                start = 0
                end = chunk_limit - ptl
                last = False
                if end >= len(tokens):
                    end = len(tokens)
                    last = True
                # Record original char idx
                char_start = offsets[start][0]
                char_end = offsets[end - 1][1]
                # Slice
                window = tokens[start:end] 
                # Embed
                prefix_text = self.tokenizer.decode(p_tokens, clean_up_tokenization_spaces=False)
                chunk_text = self.tokenizer.decode(window, clean_up_tokenization_spaces=False)
                vector = embedding_model.encode(prefix_text + chunk_text)
                yield F_EmbedTextOut.model_validate({
                    "status": "ok",
                    "vector": vector.tolist(), # NumPy array -> list
                    "vector_size": len(vector), 
                    "chunk_index": chunk_count,
                    "char_start": char_start,
                    "char_end": char_end,
                })
                del tokens[0:step]
                del offsets[:step]
                if last: break
        else:
            vector = embedding_model.encode(prefix + text)
            yield F_EmbedTextOut.model_validate({
                "status": "ok",
                "vector": vector.tolist(), # NumPy array -> list
                "vector_size": len(vector),
                "char_start": 0,
                "char_end": len(text)
            })

