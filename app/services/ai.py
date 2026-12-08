from transformers import AutoTokenizer, AutoModelForCausalLM
from functools import wraps
from threading import Lock
import time
# Modules
from app.core.config import settings

def lock_decorator(func):
    """### Thread locks `self.tokenizer` & `self.model`"""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        with self._load_lock: # Only one thread at the time
            if self.model is None or self.tokenizer is None: 
                # Init
                self.tokenizer = AutoTokenizer.from_pretrained(settings.ai_model)
                self.model = AutoModelForCausalLM.from_pretrained(
                    settings.ai_model,
                    dtype="auto",
                    device_map="auto"
                )
        return func(self, *args, **kwargs)
    return wrapper

def time_decorator(func):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        s_t = time.time()
        out = func(self, *args, **kwargs)
        return {"out": out, "elapsed": time.time() - s_t}
    return wrapper

class AIService():
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self._load_lock = Lock()

    def generate_variant(self, note_text: str):
        """Generate a single(for now) vector variation"""
        msg = f"Generate tags and keywords for following text >> {note_text} <<"
        return self.msg_ai(msg)

    #@time_decorator
    @lock_decorator
    def msg_ai(self, msg:str):
        messages = [{"role":"user", "content":msg}]
        text = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        input_device = next(self.model.parameters()).device
        ai_input = self.tokenizer(text, return_tensors="pt").to(input_device)
        out = self.model.generate(
            **ai_input,
            max_new_tokens=128
        )
        new_tokens = out[0][ai_input["input_ids"].shape[1]:] # Remove prompt from response (generate returns prompt prefix)
        ai_resp = self.tokenizer.decode(new_tokens, skip_special_tokens=True)
        return {
            "device": str(input_device), 
            "ai_resp": ai_resp
        }

    