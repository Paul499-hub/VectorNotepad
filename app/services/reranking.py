from threading import Lock
import torch
# Modules
from sentence_transformers import CrossEncoder
from app.core.config import settings

class RerankingService:
    def __init__(self) -> None:
        self.reranker_model: CrossEncoder | None = None
        self._load_lock = Lock()

    def rerank(self, query: str, notes: list[str]):
        """
        ### Returns the re-ranking scores of str notes using `BAAI/bge-reranker-v2-m3` of a given query
        Does NOT sort the returned output. Idx `0` of returned result = reranked score of note idx `0`
        Lazy loads the re-ranking model on first call.\n
        The lock lets only one thread at a time enter the with self._load_lock: block.\n 
        If two reranking requests arrive together:\n
            1. Request A takes the lock, sees None, and starts loading the model.
            2. Request B reaches the lock and waits.
            3. Request A stores the model and leaves the with block. Python releases the lock automatically.
            4. Request B takes the lock, sees the model is already there, and skips loading.
        """
        if not notes:
            return []
        # Lazy load reranker on first re-rank run
        with self._load_lock:
            if self.reranker_model is None:
                use_cuda = torch.cuda.is_available()
                self.reranker_model = CrossEncoder(
                    settings.reranker_model,
                    #"BAAI/bge-reranker-v2-m3",
                    device="cuda" if use_cuda else "cpu",
                    model_kwargs={
                        "dtype": torch.float16 if use_cuda else torch.float32,
                    },
                )
            # now it will skip next load
        return self._predict(query, notes)

    @torch.inference_mode()
    def _predict(self, query: str, notes: list[str], batch_size: int = 32):
        """## Modified reranker input function 
        - truncation now raises an error instead of silently skipping"""
        model = self.reranker_model
        model.eval()
        scores = []
        for start in range(0, len(notes), batch_size):
            batch = notes[start:start + batch_size]
            pairs = [(query, note) for note in batch]
            features = model.tokenizer(
                pairs,
                padding=True,
                truncation=False,
                return_tensors="pt",
            )
            # Validate token length before inference
            token_count = features["input_ids"].shape[1]
            if token_count > model.max_length:
                raise ValueError(
                    f"Reranker input exceeds model capacity. "
                    f"Model: {settings.reranker_model}, "
                    f"maximum tokens: {model.max_length}, "
                    f"received: {token_count}"
                )
            features.to(model.model.device)
            predictions = model.model(**features, return_dict=True)
            logits = model.activation_fn(predictions.logits)
            scores.append(logits)
        return torch.cat(scores).squeeze(-1).cpu().float().numpy()



    # ------- LEGACYT / DEPRECATED 
    def _old_rerank(self, query: str, notes: list[str]):
        # No reranker input length validation was the issue here - it can silently truncate
        """
        ### Returns the re-ranking scores of str notes using `BAAI/bge-reranker-v2-m3` of a given query
        Does NOT sort the returned output. Idx `0` of returned result = reranked score of note idx `0`
        Lazy loads the re-ranking model on first call.\n
        The lock lets only one thread at a time enter the with self._load_lock: block.\n 
        If two reranking requests arrive together:\n
            1. Request A takes the lock, sees None, and starts loading the model.
            2. Request B reaches the lock and waits.
            3. Request A stores the model and leaves the with block. Python releases the lock automatically.
            4. Request B takes the lock, sees the model is already there, and skips loading.
        """
        if not notes:
            return []
        # Lazy load reranker on first re-rank run
        with self._load_lock:
            if self.reranker_model is None:
                use_cuda = torch.cuda.is_available()
                self.reranker_model = CrossEncoder(
                    settings.reranker_model,
                    #"BAAI/bge-reranker-v2-m3",
                    device="cuda" if use_cuda else "cpu",
                    model_kwargs={
                        "dtype": torch.float16 if use_cuda else torch.float32,
                    },
                )
            # now it will skip next load
        return self.reranker_model.predict([(query, note) for note in notes])