import re
import time
import json
from model import MockModel
from db import DB


class Router:
    """
    Intelligent routing system that decides which model to use based on prompt analysis.
    """
    
    def __init__(self, policy_version='v1'):
        self.policy_version = policy_version
        self.model_map = {
            'cheap': 'phi-3-mini',
            'medium': 'llama-3-8b',
            'expensive': 'gemini-2.5'
        }
        self.mock = MockModel()
        self.db = DB('requests.db')
    
    def decide(self, prompt, metadata=None):
        """
        Enhanced multi-signal heuristic router with better classification.
        
        Args:
            prompt (str): User input prompt
            metadata (dict): Optional metadata for routing decisions
            
        Returns:
            dict: Decision dictionary with routing information
        """
        if not prompt or not isinstance(prompt, str):
            raise ValueError("Prompt must be a non-empty string")
        
        metadata = metadata or {}
        tags = []
        risk = 'low'
        latency_budget = 5.0
        
        # Analyze prompt characteristics
        word_count = len(prompt.split())
        has_question = '?' in prompt
        
        # Priority 1: Sensitive data detection (highest priority)
        if re.search(r"\bpassword\b|\bssn\b|\bsecret\b|\bapi[_\s]?key\b|\btoken\b|\bcredit[_\s]?card\b", prompt, re.I):
            task = 'sensitive'
            model = self.model_map['expensive']
            confidence = 0.99
            risk = 'high'
            tags.append('sensitive')
            latency_budget = 5.0
        
        # Priority 2: Code generation/analysis
        elif re.search(r"\bdef\b|\bclass\b|\bimport\b|print\(|npm|package\.json|function\s*\(|```|<code>|write.*code|debug|algorithm", prompt, re.I):
            task = 'code'
            model = self.model_map['medium']
            confidence = 0.85
            tags.append('code')
            latency_budget = 10.0
        
        # Priority 3: Complex reasoning indicators
        elif re.search(r"\bexplain\b|\banalyze\b|\bcompare\b|\bevaluate\b|\bwhy\b|\bhow does\b|\bwhat if\b|\breason", prompt, re.I) and word_count > 10:
            task = 'reasoning'
            model = self.model_map['expensive']
            confidence = 0.75
            tags.append('reasoning')
            latency_budget = 8.0
        
        # Priority 4: Creative writing (needs expensive model)
        elif re.search(r"\bwrite\s+(a|an)\s+(story|poem|essay|article)|creative|compose|generate.*text", prompt, re.I) and word_count > 5:
            task = 'creative_writing'
            model = self.model_map['expensive']
            confidence = 0.8
            tags.append('creative')
            latency_budget = 10.0
        
        # Priority 5: Mathematical/analytical tasks
        elif re.search(r"\bcalculate\b|\bsolve\b|\bmath\b|\bequation\b|\bproof\b|\bderive\b", prompt, re.I):
            task = 'mathematical'
            model = self.model_map['medium']
            confidence = 0.8
            tags.append('math')
            latency_budget = 7.0
        
        # Priority 6: Very short simple queries (< 10 words)
        elif word_count < 10 and not has_question:
            task = 'simple_query'
            model = self.model_map['cheap']
            confidence = 0.85
            tags.append('simple')
            latency_budget = 1.0
        
        # Priority 7: Short factual questions (10-30 words)
        elif word_count < 30 and (has_question or re.search(r"\bwhat is\b|\bwho is\b|\bwhen\b|\bwhere\b", prompt, re.I)):
            task = 'factual_qa'
            model = self.model_map['medium']
            confidence = 0.8
            tags.append('qa')
            latency_budget = 3.0
        
        # Priority 8: Summarization tasks
        elif re.search(r"\bsummarize\b|\bsummary\b|\btldr\b|\bbriefly\b|\bin short\b", prompt, re.I):
            task = 'summarization'
            model = self.model_map['cheap']
            confidence = 0.9
            tags.append('summary')
            latency_budget = 2.0
        
        # Priority 9: Long complex prompts (default to expensive)
        elif word_count > 50:
            task = 'complex_reasoning'
            model = self.model_map['expensive']
            confidence = 0.7
            tags.append('complex')
            latency_budget = 12.0
        
        # Default: Medium complexity
        else:
            task = 'general'
            model = self.model_map['medium']
            confidence = 0.65
            tags.append('general')
            latency_budget = 5.0
        
        decision = {
            'task': task,
            'model': model,
            'confidence': confidence,
            'risk': risk,
            'latency_budget': latency_budget,
            'tags': tags,
            'policy_version': self.policy_version
        }
        
        return decision
    
    def call_model(self, decision, prompt):
        """
        Calls the mapped model based on decision.
        
        Args:
            decision (dict): Router decision
            prompt (str): User prompt
            
        Returns:
            tuple: (response, tokens)
        """
        if not decision or 'model' not in decision:
            raise ValueError("Invalid decision object")
        
        model_name = decision['model']
        
        try:
            # Here we use a mock model for demonstration
            resp, tokens = self.mock.run(model_name, prompt)
            return resp, tokens
        except Exception as e:
            raise RuntimeError(f"Model execution failed: {str(e)}")
    
    def fallback(self, decision, reason=""):
        """
        Fallback mechanism for low confidence or failure scenarios.
        
        Args:
            decision (dict): Original decision
            reason (str): Reason for fallback
            
        Returns:
            dict: Updated decision with fallback model
        """
        new = decision.copy()
        new['fallback_reason'] = reason or "confidence_threshold"
        new['model'] = self.model_map['expensive']
        new['confidence'] = 0.99
        new['policy_version'] = self.policy_version + "-fallback"
        new['is_fallback'] = True
        return new
    
    def log_request(self, req_id, user_id, prompt, decision, latency, tokens, cost_estimate=None):
        """
        Log request to database.
        
        Args:
            req_id (str): Request identifier
            user_id (str): User identifier
            prompt (str): User prompt
            decision (dict): Router decision
            latency (int): Request latency in milliseconds
            tokens (dict): Token usage information
            cost_estimate (float): Estimated cost
        """
        try:
            if cost_estimate is None:
                cost_estimate = self.estimate_cost(decision, tokens)
            
            row = {
                'request_id': req_id,
                'user_id': user_id,
                'prompt': prompt,
                'decision': decision,
                'tokens': tokens,
                'latency': latency,
                'cost_estimate': cost_estimate,
                'timestamp': time.time()
            }
            self.db.insert_request(row)
        except Exception as e:
            print(f"Failed to log request {req_id}: {str(e)}")
    
    def estimate_cost(self, decision, tokens):
        """
        Estimate the cost of a request based on model and token usage.
        
        Args:
            decision (dict): Router decision
            tokens (dict or int): Token usage (dict with 'total' or int)
            
        Returns:
            float: Estimated cost in USD
        """
        per_token = {
            'phi-3-mini': 0.00001,
            'llama-3-8b': 0.00003,
            'gemini-2.5': 0.00006
        }
        
        model = decision.get('model', '')
        rate = per_token.get(model, 0)
        
        # Handle different token formats
        if isinstance(tokens, dict):
            total_tokens = tokens.get('total', 0)
        else:
            total_tokens = int(tokens) if tokens else 0
        
        return rate * total_tokens
    
    def get_stats(self):
        """
        Get routing statistics from database.
        
        Returns:
            dict: Statistics about routing decisions
        """
        try:
            requests = self.db.fetch_all(limit=1000)
            
            if not requests:
                return {
                    'total_requests': 0,
                    'models_used': {},
                    'tasks': {},
                    'avg_confidence': 0,
                    'total_cost': 0
                }
            
            models_used = {}
            tasks = {}
            total_confidence = 0
            total_cost = 0
            
            for req in requests:
                decision = req.get('decision', {})
                model = decision.get('model', 'unknown')
                task = decision.get('task', 'unknown')
                confidence = decision.get('confidence', 0)
                
                models_used[model] = models_used.get(model, 0) + 1
                tasks[task] = tasks.get(task, 0) + 1
                total_confidence += confidence
                total_cost += req.get('cost_estimate', 0)
            
            return {
                'total_requests': len(requests),
                'models_used': models_used,
                'tasks': tasks,
                'avg_confidence': total_confidence / len(requests),
                'total_cost': total_cost
            }
        except Exception as e:
            print(f"Failed to get stats: {str(e)}")
            return {}
    
    def test_routing(self, test_prompts=None):
        """
        Test routing decisions on sample prompts for debugging.
        
        Args:
            test_prompts (list): Optional list of prompts to test
            
        Returns:
            list: List of routing decisions for each prompt
        """
        if test_prompts is None:
            test_prompts = [
                "Hi",
                "What is Python?",
                "Explain quantum computing in detail",
                "Write a function to sort an array",
                "def bubble_sort(arr):",
                "Summarize this article",
                "My password is 12345",
                "Compare machine learning vs deep learning",
                "Calculate the derivative of x^2",
                "Write a creative story about a dragon",
                "Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 10
            ]
        
        results = []
        for prompt in test_prompts:
            decision = self.decide(prompt, {})
            results.append({
                'prompt': prompt[:50] + ('...' if len(prompt) > 50 else ''),
                'words': len(prompt.split()),
                'task': decision['task'],
                'model': decision['model'],
                'confidence': decision['confidence']
            })
        
        return results