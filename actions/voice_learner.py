"""
Voice Command Learning Module — Intelligent Pattern Recognition

Learns user voice patterns, command preferences, and optimizes
response strategies based on usage analytics.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from database.db_manager import get_db
from collections import Counter

class VoiceCommandLearner:
    """Learn from voice command patterns"""
    
    def __init__(self):
        self.db = get_db()
        self.learning_threshold = 10  # Learn after N commands
    
    def log_command(self, command: str, action: str, success: bool = True, response_time: float = 0):
        """Log a voice command execution"""
        self.db.add_voice_command(command, action, success)
        self.db.log_metric('voice_command_time', response_time, {'action': action})
    
    def get_command_suggestions(self, partial_input: str) -> List[str]:
        """Suggest commands based on user's command history"""
        commands = self.db.get_recent_voice_commands(limit=500)
        suggestions = []
        
        for cmd in commands:
            full_cmd = cmd.get('command', '')
            if full_cmd.lower().startswith(partial_input.lower()):
                suggestions.append(full_cmd)
        
        # Return most frequently used suggestions
        counter = Counter(suggestions)
        return [s[0] for s in counter.most_common(5)]
    
    def get_personalized_shortcuts(self) -> Dict[str, str]:
        """Get user's most-used command shortcuts"""
        commands = self.db.get_recent_voice_commands(limit=500)
        counter = Counter([c.get('action') for c in commands])
        
        shortcuts = {}
        for action, count in counter.most_common(10):
            # Create a shortcut for frequent commands
            shortcut_name = action.replace('_', ' ').title()
            shortcuts[shortcut_name] = action
        
        return shortcuts
    
    def get_optimal_response_style(self) -> Dict[str, str]:
        """Determine optimal response style based on patterns"""
        conversations = self.db.get_recent_conversations(limit=50)
        
        avg_response_length = sum(len(c.get('ai', '')) for c in conversations) / max(1, len(conversations))
        
        if avg_response_length < 100:
            style = 'concise'
        elif avg_response_length < 300:
            style = 'balanced'
        else:
            style = 'detailed'
        
        return {
            'style': style,
            'avg_length': int(avg_response_length),
            'recommendation': f'User prefers {style} responses (~{int(avg_response_length)} chars)',
        }
    
    def predict_next_action(self) -> List[Tuple[str, float]]:
        """Predict what the user might want to do next"""
        commands = self.db.get_recent_voice_commands(limit=500)
        
        if len(commands) < 3:
            return []
        
        # Look at command sequences
        sequences = {}
        for i in range(len(commands) - 1):
            curr = commands[i].get('action')
            next_action = commands[i + 1].get('action')
            
            key = (curr, next_action)
            sequences[key] = sequences.get(key, 0) + 1
        
        # Get most likely next actions
        predictions = []
        for (curr, next_a), count in sequences.items():
            probability = count / max(1, len(commands))
            if probability > 0.1:  # At least 10% probability
                predictions.append((next_a, probability))
        
        return sorted(predictions, key=lambda x: x[1], reverse=True)[:5]
    
    def get_learning_report(self) -> Dict:
        """Generate learning analytics report"""
        stats = self.db.get_command_stats()
        effectiveness = self.db.get_recent_voice_commands(limit=1000)
        
        success_count = len([c for c in effectiveness if c.get('success')])
        total_count = len(effectiveness)
        
        return {
            'commands_learned': len(stats),
            'total_executions': total_count,
            'success_rate': f"{(success_count / max(1, total_count) * 100):.1f}%",
            'most_used': max(stats.items(), key=lambda x: x[1])[0] if stats else 'N/A',
            'optimal_style': self.get_optimal_response_style(),
            'predictable_patterns': len(self.predict_next_action()) > 0,
        }
