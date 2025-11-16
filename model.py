import time
import random

class MockModel:
    def run(self, model_name, prompt):
        # simulate different latencies & token usage
        base = {'phi-3-mini': 0.05, 'llama-3-8b': 0.2, 'gpt-4o': 0.5}
        tokens = min(1024, max(10, len(prompt.split()) * 2))
        latency = base.get(model_name, 0.1) + (tokens / 2000.0)
        time.sleep(latency)
        resp = f"[simulated:{model_name}] response for: " + (prompt[:200])
        # randomness in quality not simulated here
        return resp, tokens
