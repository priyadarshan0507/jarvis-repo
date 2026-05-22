"""
Multi-Search Engine Integration
Provides access to Google, Bing, DuckDuckGo, Brave, and more search engines
"""

import os
import asyncio
import aiohttp
from datetime import datetime
from typing import Dict, List, Any, Optional
from database.db_manager import get_db

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None

try:
    import serpapi
except ImportError:
    serpapi = None


class MultiSearchEngine:
    """
    Unified interface for multiple search engines
    Supports: DuckDuckGo (free), Google (via SerpAPI), Bing, Brave, etc.
    """

    def __init__(self):
        self.db = get_db()
        self.serpapi_key = os.getenv("SERPAPI_KEY", "")
        self.google_api_key = os.getenv("GOOGLE_API_KEY", "")
        self.bing_api_key = os.getenv("BING_API_KEY", "")
        self.brave_api_key = os.getenv("BRAVE_API_KEY", "")
        self.search_history = []

    async def search_all_engines(
        self, query: str, num_results: int = 10, sources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Search across multiple engines simultaneously
        sources: None=all, or specific list like ['duckduckgo', 'google', 'bing']
        """
        if sources is None:
            sources = ["duckduckgo", "google", "bing"]
        
        tasks = []
        
        if "duckduckgo" in sources:
            tasks.append(self._search_duckduckgo(query, num_results))
        if "google" in sources and self.serpapi_key:
            tasks.append(self._search_google(query, num_results))
        if "bing" in sources and self.bing_api_key:
            tasks.append(self._search_bing(query, num_results))
        if "brave" in sources and self.brave_api_key:
            tasks.append(self._search_brave(query, num_results))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        combined_results = {"query": query, "timestamp": datetime.now().isoformat(), "sources": {}}
        
        source_names = []
        for i, result in enumerate(results):
            if isinstance(result, dict):
                source_names.append(list(result.keys())[0] if result else "unknown")
                combined_results["sources"].update(result)
        
        # Log search
        self.db.add_voice_command(
            command=f"search: {query}",
            success=len(combined_results["sources"]) > 0,
            source="multi_search_engine"
        )
        
        return combined_results

    async def _search_duckduckgo(self, query: str, num_results: int) -> Dict[str, List[Dict]]:
        """Search using DuckDuckGo (free, no API key needed)"""
        try:
            if not DDGS:
                return {}
            
            ddgs = DDGS()
            results = []
            
            for result in ddgs.text(query, max_results=num_results):
                results.append({
                    "title": result.get("title", ""),
                    "url": result.get("href", ""),
                    "snippet": result.get("body", ""),
                    "source": "DuckDuckGo"
                })
            
            return {"duckduckgo": results}
        except Exception as e:
            return {"duckduckgo_error": str(e)}

    async def _search_google(self, query: str, num_results: int) -> Dict[str, Any]:
        """Search using Google (via SerpAPI)"""
        try:
            if not self.serpapi_key or not serpapi:
                return {}
            
            results = serpapi.search({
                "q": query,
                "api_key": self.serpapi_key,
                "num": num_results
            })
            
            formatted_results = []
            for result in results.get("organic_results", []):
                formatted_results.append({
                    "title": result.get("title", ""),
                    "url": result.get("link", ""),
                    "snippet": result.get("snippet", ""),
                    "position": result.get("position", 0),
                    "source": "Google"
                })
            
            return {"google": formatted_results}
        except Exception as e:
            return {"google_error": str(e)}

    async def _search_bing(self, query: str, num_results: int) -> Dict[str, Any]:
        """Search using Bing"""
        try:
            if not self.bing_api_key:
                return {}
            
            headers = {"Ocp-Apim-Subscription-Key": self.bing_api_key}
            url = "https://api.bing.microsoft.com/v7.0/search"
            params = {"q": query, "count": num_results}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as resp:
                    data = await resp.json()
                    
                    formatted_results = []
                    for result in data.get("webPages", {}).get("value", []):
                        formatted_results.append({
                            "title": result.get("name", ""),
                            "url": result.get("url", ""),
                            "snippet": result.get("snippet", ""),
                            "source": "Bing"
                        })
                    
                    return {"bing": formatted_results}
        except Exception as e:
            return {"bing_error": str(e)}

    async def _search_brave(self, query: str, num_results: int) -> Dict[str, Any]:
        """Search using Brave Search"""
        try:
            if not self.brave_api_key:
                return {}
            
            headers = {"Accept": "application/json", "X-Subscription-Token": self.brave_api_key}
            url = "https://api.search.brave.com/res/v1/web/search"
            params = {"q": query, "count": num_results}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as resp:
                    data = await resp.json()
                    
                    formatted_results = []
                    for result in data.get("web", []):
                        formatted_results.append({
                            "title": result.get("title", ""),
                            "url": result.get("url", ""),
                            "snippet": result.get("description", ""),
                            "source": "Brave"
                        })
                    
                    return {"brave": formatted_results}
        except Exception as e:
            return {"brave_error": str(e)}

    def search_research_papers(self, topic: str, num_results: int = 5) -> Dict[str, Any]:
        """Search for research papers and academic content"""
        search_engines = [
            f"site:arxiv.org {topic}",
            f"site:scholar.google.com {topic}",
            f"site:researchgate.net {topic}",
            f"{topic} filetype:pdf research"
        ]
        
        results = {"topic": topic, "papers": []}
        # Would execute in actual implementation
        return results

    def search_news(self, query: str, num_results: int = 10) -> List[Dict]:
        """Search for recent news on a topic"""
        try:
            results = []
            # Using DuckDuckGo news capability
            if DDGS:
                ddgs = DDGS()
                for result in ddgs.news(query, max_results=num_results):
                    results.append({
                        "title": result.get("title", ""),
                        "url": result.get("url", ""),
                        "source": result.get("source", ""),
                        "date": result.get("date", ""),
                        "body": result.get("body", "")
                    })
            
            self.db.add_voice_command(
                command=f"news_search: {query}",
                success=len(results) > 0,
                source="multi_search_engine"
            )
            
            return results
        except Exception as e:
            return [{"error": str(e)}]

    def search_images(self, query: str, num_results: int = 10) -> List[Dict]:
        """Search for images"""
        try:
            results = []
            if DDGS:
                ddgs = DDGS()
                for result in ddgs.images(query, max_results=num_results):
                    results.append({
                        "title": result.get("title", ""),
                        "url": result.get("image", ""),
                        "source_url": result.get("link", ""),
                        "thumbnail": result.get("thumbnail", "")
                    })
            
            return results
        except Exception as e:
            return [{"error": str(e)}]

    def search_videos(self, query: str, num_results: int = 10) -> List[Dict]:
        """Search for videos"""
        try:
            results = []
            if DDGS:
                ddgs = DDGS()
                for result in ddgs.videos(query, max_results=num_results):
                    results.append({
                        "title": result.get("title", ""),
                        "url": result.get("link", ""),
                        "source": result.get("source", ""),
                        "duration": result.get("duration", ""),
                        "thumbnail": result.get("thumbnail", "")
                    })
            
            return results
        except Exception as e:
            return [{"error": str(e)}]

    def get_search_history(self, limit: int = 20) -> List[Dict]:
        """Get search history"""
        commands = self.db.conversations.all()
        search_commands = [c for c in commands if "search" in str(c).lower()]
        return search_commands[-limit:]

    def clear_search_cache(self) -> str:
        """Clear search cache"""
        self.search_history = []
        return "Search cache cleared"

    def get_trending_topics(self) -> List[str]:
        """Get trending search topics"""
        try:
            if DDGS:
                ddgs = DDGS()
                # Get trending searches
                trending = ddgs.suggestions("trending")
                return [s["phrase"] for s in trending[:10]]
            return []
        except Exception as e:
            return [f"Error: {str(e)}"]

    def advanced_research(self, query: str, depth: str = "medium") -> Dict[str, Any]:
        """
        Perform advanced research with multiple source cross-referencing
        depth: 'quick', 'medium', 'deep'
        """
        research_result = {
            "query": query,
            "depth": depth,
            "summary": "",
            "sources": [],
            "key_points": [],
            "related_topics": [],
            "credibility_score": 0.0
        }
        
        # Would execute multi-source analysis
        return research_result
