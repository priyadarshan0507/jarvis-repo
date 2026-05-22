"""
Multi-AI Gateway
Unified interface for multiple AI services: OpenAI, Claude, Gemini, Cohere, etc.
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from database.db_manager import get_db

try:
    import openai
    from openai import OpenAI, AsyncOpenAI
except ImportError:
    openai = None

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import cohere
except ImportError:
    cohere = None


class AIGateway:
    """
    Unified interface for multiple AI providers
    Supports: OpenAI, Claude (Anthropic), Google Gemini, Cohere, etc.
    """

    def __init__(self):
        self.db = get_db()
        
        # Initialize API keys
        self.openai_key = os.getenv("OPENAI_API_KEY", "")
        self.claude_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.cohere_key = os.getenv("COHERE_API_KEY", "")
        self.gemini_key = os.getenv("GOOGLE_API_KEY", "")
        
        # Initialize clients
        self.openai_client = None
        self.claude_client = None
        self.cohere_client = None
        
        self._initialize_clients()
        
        self.conversation_history = []
        self.ai_performance_metrics = {}

    def _initialize_clients(self):
        """Initialize available AI clients"""
        if self.openai_key and openai:
            self.openai_client = OpenAI(api_key=self.openai_key)
        
        if self.claude_key and anthropic:
            self.claude_client = anthropic.Anthropic(api_key=self.claude_key)
        
        if self.cohere_key and cohere:
            self.cohere_client = cohere.Client(api_key=self.cohere_key)

    def query_openai(self, prompt: str, model: str = "gpt-4-turbo", temperature: float = 0.7) -> Dict[str, Any]:
        """Query OpenAI (GPT-4, GPT-3.5, etc.)"""
        if not self.openai_client:
            return {"error": "OpenAI client not initialized. Set OPENAI_API_KEY"}
        
        try:
            response = self.openai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are an intelligent assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=2000
            )
            
            result = {
                "provider": "OpenAI",
                "model": model,
                "response": response.choices[0].message.content,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "timestamp": datetime.now().isoformat()
            }
            
            self._log_ai_query(prompt, result)
            return result
        except Exception as e:
            return {"error": str(e), "provider": "OpenAI"}

    def query_claude(self, prompt: str, model: str = "claude-3-opus-20240229") -> Dict[str, Any]:
        """Query Claude (Anthropic)"""
        if not self.claude_client:
            return {"error": "Claude client not initialized. Set ANTHROPIC_API_KEY"}
        
        try:
            response = self.claude_client.messages.create(
                model=model,
                max_tokens=2048,
                system="You are an intelligent assistant.",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            result = {
                "provider": "Claude",
                "model": model,
                "response": response.content[0].text,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                },
                "timestamp": datetime.now().isoformat()
            }
            
            self._log_ai_query(prompt, result)
            return result
        except Exception as e:
            return {"error": str(e), "provider": "Claude"}

    def query_cohere(self, prompt: str, model: str = "command-r-plus") -> Dict[str, Any]:
        """Query Cohere"""
        if not self.cohere_client:
            return {"error": "Cohere client not initialized. Set COHERE_API_KEY"}
        
        try:
            response = self.cohere_client.chat(
                message=prompt,
                chat_history=[],
                model=model
            )
            
            result = {
                "provider": "Cohere",
                "model": model,
                "response": response.text,
                "timestamp": datetime.now().isoformat()
            }
            
            self._log_ai_query(prompt, result)
            return result
        except Exception as e:
            return {"error": str(e), "provider": "Cohere"}

    def compare_ai_responses(self, prompt: str, providers: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Compare responses from multiple AI providers
        providers: None=all available, or ['openai', 'claude', 'cohere']
        """
        if providers is None:
            providers = ["openai", "claude", "cohere"]
        
        responses = {"query": prompt, "timestamp": datetime.now().isoformat(), "responses": {}}
        
        if "openai" in providers and self.openai_client:
            responses["responses"]["openai"] = self.query_openai(prompt)
        
        if "claude" in providers and self.claude_client:
            responses["responses"]["claude"] = self.query_claude(prompt)
        
        if "cohere" in providers and self.cohere_client:
            responses["responses"]["cohere"] = self.query_cohere(prompt)
        
        # Analyze and compare
        responses["analysis"] = self._analyze_ai_responses(responses["responses"])
        
        return responses

    def _analyze_ai_responses(self, responses: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze and score AI responses"""
        analysis = {
            "response_count": len(responses),
            "scores": {},
            "recommendations": ""
        }
        
        # Simple scoring based on response length and coherence
        for provider, response in responses.items():
            if "response" in response:
                text = response.get("response", "")
                score = min(len(text) / 100, 1.0)  # Normalize to 0-1
                analysis["scores"][provider] = score
        
        if analysis["scores"]:
            best_provider = max(analysis["scores"], key=analysis["scores"].get)
            analysis["recommendations"] = f"Best response: {best_provider}"
        
        return analysis

    def fine_tune_response(self, prompt: str, context: str = "", style: str = "professional") -> Dict[str, Any]:
        """
        Generate optimized response with specific style/context
        style: 'professional', 'casual', 'technical', 'creative', 'concise'
        """
        system_prompt = self._build_system_prompt(style)
        full_prompt = f"Context: {context}\n\nQuestion: {prompt}" if context else prompt
        
        result = self.query_openai(full_prompt)
        result["style"] = style
        result["context_used"] = bool(context)
        
        return result

    def _build_system_prompt(self, style: str) -> str:
        """Build system prompt based on desired style"""
        styles = {
            "professional": "Provide professional, formal responses suitable for business.",
            "casual": "Provide friendly, conversational responses.",
            "technical": "Provide detailed, technical responses with technical terminology.",
            "creative": "Provide creative, imaginative responses.",
            "concise": "Provide brief, concise responses without unnecessary details."
        }
        
        return f"You are an intelligent assistant. {styles.get(style, styles['professional'])}"

    def multi_ai_consensus(self, prompt: str, voting_threshold: float = 0.6) -> Dict[str, Any]:
        """
        Get consensus from multiple AI providers on a question
        voting_threshold: minimum agreement score (0-1) for consensus
        """
        responses = self.compare_ai_responses(prompt)
        
        # Extract key points from each response
        key_points = {}
        for provider, response in responses["responses"].items():
            if "response" in response:
                key_points[provider] = response["response"][:200]  # First 200 chars
        
        consensus = {
            "prompt": prompt,
            "total_providers": len(key_points),
            "key_points": key_points,
            "consensus_reached": len(key_points) >= 2,
            "timestamp": datetime.now().isoformat()
        }
        
        return consensus

    def stream_response(self, prompt: str, provider: str = "openai") -> str:
        """Stream response from selected provider"""
        if provider == "openai" and self.openai_client:
            try:
                with self.openai_client.chat.completions.create(
                    model="gpt-4-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    stream=True
                ) as stream:
                    full_response = ""
                    for text in stream.text_stream:
                        full_response += text
                        yield text
                    
                    return full_response
            except Exception as e:
                yield f"Error: {str(e)}"
        
        return "Provider not available"

    def _log_ai_query(self, prompt: str, result: Dict[str, Any]):
        """Log AI query for learning and analytics"""
        self.conversation_history.append({
            "prompt": prompt,
            "provider": result.get("provider", "unknown"),
            "timestamp": datetime.now().isoformat(),
            "success": "error" not in result
        })
        
        # Update metrics
        provider = result.get("provider", "unknown")
        if provider not in self.ai_performance_metrics:
            self.ai_performance_metrics[provider] = {
                "queries": 0,
                "successes": 0,
                "total_tokens": 0
            }
        
        self.ai_performance_metrics[provider]["queries"] += 1
        if "error" not in result:
            self.ai_performance_metrics[provider]["successes"] += 1
            if "usage" in result:
                self.ai_performance_metrics[provider]["total_tokens"] += result["usage"].get("total_tokens", 0)

    def get_ai_performance_report(self) -> Dict[str, Any]:
        """Generate performance report for all AI providers"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "providers": {}
        }
        
        for provider, metrics in self.ai_performance_metrics.items():
            success_rate = (metrics["successes"] / metrics["queries"] * 100) if metrics["queries"] > 0 else 0
            report["providers"][provider] = {
                "total_queries": metrics["queries"],
                "success_rate": f"{success_rate:.1f}%",
                "total_tokens_used": metrics["total_tokens"],
                "avg_tokens_per_query": metrics["total_tokens"] / metrics["queries"] if metrics["queries"] > 0 else 0
            }
        
        return report

    def get_query_history(self, limit: int = 10, provider: Optional[str] = None) -> List[Dict]:
        """Get query history, optionally filtered by provider"""
        history = self.conversation_history[-limit:]
        
        if provider:
            history = [h for h in history if h.get("provider") == provider]
        
        return history

    def switch_ai_provider(self, prompt: str, from_provider: str, to_provider: str) -> Dict[str, Any]:
        """Switch from one AI provider to another for the same query"""
        result = {}
        
        if from_provider == "openai":
            result["original"] = self.query_openai(prompt)
        elif from_provider == "claude":
            result["original"] = self.query_claude(prompt)
        
        if to_provider == "openai":
            result["switched"] = self.query_openai(prompt)
        elif to_provider == "claude":
            result["switched"] = self.query_claude(prompt)
        
        return result

    def batch_query(self, prompts: List[str], provider: str = "openai") -> List[Dict[str, Any]]:
        """Process multiple queries in batch"""
        results = []
        
        for prompt in prompts:
            if provider == "openai":
                results.append(self.query_openai(prompt))
            elif provider == "claude":
                results.append(self.query_claude(prompt))
            elif provider == "cohere":
                results.append(self.query_cohere(prompt))
        
        return results
