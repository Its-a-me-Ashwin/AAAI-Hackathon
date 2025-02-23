from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
import torch

class DeepSeekHandler:
    def __init__(self):
        self.model_name = "deepseek-ai/deepseek-moe-16b-chat"
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            device_map="auto",
            torch_dtype=torch.float16,
            load_in_4bit=True,
            trust_remote_code=True
        )
        self.generator = pipeline(
            "text-generation",
            model=self.model,
            tokenizer=self.tokenizer,
            max_new_tokens=200
        )

    def generate_fake_news(self, real_news):
        prompt = f"""Generate a plausible but subtly misleading version of this news story. 
        Introduce small numerical errors, logical inconsistencies, or biased language:
        
        Original: {real_news}
        Fake Version:"""
        
        return self.generator(
            prompt,
            temperature=0.7,
            repetition_penalty=1.1,
            do_sample=True
        )[0]['generated_text']

    def analyze_discrepancies(self, real, fake):
        prompt = f"""Compare these two news versions and identify 3 subtle differences:
        
        Real: {real}
        Fake: {fake}
        
        Differences:
        1. Numerical discrepancy: 
        2. Logical inconsistency:
        3. Bias introduced:"""
        
        return self.generator(prompt, max_new_tokens=150)[0]['generated_text']

if __name__ == "__main__":
    handler = DeepSeekHandler()