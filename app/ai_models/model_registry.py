from sentence_transformers import SentenceTransformer, CrossEncoder
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
# Modules
from app.core.config import settings


# ----------- Embedding into vectors for qdrant models

# Set model precision
model_kwargs = {}
if (
        settings.embedding_model == "intfloat/e5-mistral-7b-instruct"
        and torch.cuda.is_available()
    ):
    model_kwargs["dtype"] = torch.bfloat16

embedding_model = SentenceTransformer(
    settings.embedding_model,
    trust_remote_code=True,
    model_kwargs=model_kwargs,
)

if settings.embedding_model == "Alibaba-NLP/gte-Qwen2-1.5B-instruct":
    embedding_model[0].auto_model.config.use_cache = False
