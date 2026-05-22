"""
Context Manager — Conversation History & Smart Context

Maintains conversation context for better responses and
user understanding across multiple interactions.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
from database.db_manager import get_db

class ContextManager:
    """Manage conversation context and history"""
    
    def __init__(self):
        self.db = get_db()
        self.current_context = {
            'user_name': 'User',
            'mode': 'normal',
            'focus': 'general',
            'sentiment': 'neutral',
            'recent_topics': [],
        }
    
    def add_interaction(self, user_msg: str, ai_response: str, metadata: Dict = None):
        """Log conversation and update context"""
        if metadata is None:
            metadata = {}
        
        # Extract context from user message
        self._update_context(user_msg)
        
        # Add metadata
        metadata.update(self.current_context)
        
        # Store in database
        self.db.add_conversation(user_msg, ai_response, metadata)
    
    def _update_context(self, user_msg: str):
        """Update context based on user message"""
        # Update recent topics
        words = user_msg.lower().split()
        important_words = [w for w in words if len(w) > 4]
        
        if important_words:
            self.current_context['recent_topics'].extend(important_words[-3:])
            self.current_context['recent_topics'] = self.current_context['recent_topics'][-10:]
        
        # Detect sentiment (simple heuristic)
        negative_words = ['bad', 'wrong', 'error', 'fail', 'problem', 'issue']
        positive_words = ['good', 'great', 'awesome', 'perfect', 'excellent']
        
        neg_count = sum(1 for w in words if w in negative_words)
        pos_count = sum(1 for w in words if w in positive_words)
        
        if neg_count > pos_count:
            self.current_context['sentiment'] = 'negative'
        elif pos_count > neg_count:
            self.current_context['sentiment'] = 'positive'
        else:
            self.current_context['sentiment'] = 'neutral'
    
    def get_context_prompt(self) -> str:
        """Generate context-aware system prompt"""
        topics = ', '.join(self.current_context['recent_topics'][-5:]) if self.current_context['recent_topics'] else 'general topics'
        
        return f"""
You are an AI assistant. The user is currently interested in: {topics}.
Current conversation sentiment: {self.current_context['sentiment']}.
Mode: {self.current_context['mode']}.

Be concise, direct, and use provided tools when needed. Adapt your tone based on user sentiment.
"""
    
    def get_conversation_history(self, limit: int = 10) -> List[Dict]:
        """Get recent conversation history"""
        return self.db.get_recent_conversations(limit)
    
    def get_topics_summary(self) -> Dict[str, Any]:
        """Get summary of discussed topics"""
        conversations = self.db.get_recent_conversations(limit=100)
        all_words = []
        
        for conv in conversations:
            user_msg = conv.get('user', '')
            words = user_msg.lower().split()
            all_words.extend([w for w in words if len(w) > 4])
        
        # Count word frequency
        word_freq = {}
        for word in all_words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        top_topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            'primary_topics': [t[0] for t in top_topics],
            'total_interactions': len(conversations),
            'avg_message_length': sum(len(c.get('user', '')) for c in conversations) / max(1, len(conversations)),
        }
    
    def set_mode(self, mode: str):
        """Set conversation mode (e.g., 'technical', 'creative', 'formal')"""
        self.current_context['mode'] = mode
    
    def set_focus(self, focus: str):
        """Set focus area (e.g., 'coding', 'writing', 'analysis')"""
        self.current_context['focus'] = focus
    
    def get_user_preferences(self) -> Dict[str, Any]:
        """Get learned user preferences"""
        stats = self.db.get_statistics()
        
        return {
            'most_used_features': self.db.db.table('voice_commands').all()[-5:],
            'favorite_commands': self.db.get_favorites(),
            'total_interactions': stats.get('conversations', 0),
        }
