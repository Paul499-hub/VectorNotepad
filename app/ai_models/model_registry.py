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

# ----------- AI for variant_vector generation
vv_model_name = None
vv_tokenizer = None
vv_model = None
if False: # <--- disabled for now. POST `/vector_variant_generator/send_msg_to_ai` won't work. Plan is to load from url in future
    pass
    vv_model_name = "Qwen/Qwen2.5-1.5B-Instruct"
    vv_model_name = "Qwen/Qwen2.5-3B-Instruct"
    #vv_model_name = "Qwen/Qwen3-4B-Instruct-2507"
    #vv_model_name = "Qwen/Qwen2.5-14B-Instruct"
    vv_tokenizer = AutoTokenizer.from_pretrained(vv_model_name)
    vv_model = AutoModelForCausalLM.from_pretrained(
        vv_model_name,
        dtype="auto",
        device_map="auto",
    )
    # Qwen/Qwen3-4B-Instruct-2507
    # microsoft/Phi-4-mini-instruct
    # google/gemma-3-4b-it
    print(f"[vv_model device_map]:{vv_model.hf_device_map}")

# ---------- Reranking retrieved notes
# ------ WILL LAZY LOAD in RerankingService on first rerank call
# reranker_model = CrossEncoder(
#     "BAAI/bge-reranker-v2-m3",
#     device="cuda",
#     model_kwargs={"dtype": torch.float16}
# )