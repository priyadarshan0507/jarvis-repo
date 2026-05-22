"""
Analytics & Statistics Module — Performance Tracking

Provides real-time analytics for JARVIS usage patterns,
response times, and effectiveness metrics.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Any
from database.db_manager import get_db
import statistics

class JarvisAnalytics:
    """Track and analyze JARVIS performance"""
    
    def __init__(self):
        self.db = get_db()
    
    def get_usage_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get usage summary for past N days"""
        conversations = self.db.get_recent_conversations(limit=1000)
        
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        recent = [c for c in conversations if c.get('timestamp', '') >= cutoff]
        
        return {
            'total_interactions': len(recent),
            'average_per_day': len(recent) / max(1, days),
            'most_active_hour': self._get_active_hour(recent),
            'average_response_length': statistics.mean([len(c.get('ai', '')) for c in recent]) if recent else 0,
        }
    
    def get_command_effectiveness(self) -> Dict[str, Any]:
        """Analyze command success rates"""
        stats = self.db.get_command_stats()
        commands = self.db.db.table('voice_commands').all()
        
        success_count = len([c for c in commands if c.get('success')])
        total_count = len(commands)
        success_rate = (success_count / total_count * 100) if total_count > 0 else 0
        
        return {
            'total_commands': total_count,
            'successful': success_count,
            'success_rate_percent': success_rate,
            'top_commands': sorted(stats.items(), key=lambda x: x[1], reverse=True)[:5],
        }
    
    def get_task_completion_rate(self) -> Dict[str, Any]:
        """Analyze task completion"""
        all_tasks = self.db.db.table('tasks').all()
        completed = len([t for t in all_tasks if t.get('completed')])
        total = len(all_tasks)
        
        return {
            'total_tasks': total,
            'completed': completed,
            'pending': total - completed,
            'completion_rate_percent': (completed / total * 100) if total > 0 else 0,
        }
    
    def get_most_used_features(self, limit: int = 5) -> List[str]:
        """Get most frequently used features"""
        conversations = self.db.get_recent_conversations(limit=1000)
        features = {}
        
        for conv in conversations:
            metadata = conv.get('metadata', {})
            feature = metadata.get('feature', 'unknown')
            features[feature] = features.get(feature, 0) + 1
        
        sorted_features = sorted(features.items(), key=lambda x: x[1], reverse=True)
        return [f[0] for f in sorted_features[:limit]]
    
    def _get_active_hour(self, conversations: List) -> int:
        """Find most active hour"""
        hours = {}
        for conv in conversations:
            try:
                ts = datetime.fromisoformat(conv.get('timestamp', ''))
                hour = ts.hour
                hours[hour] = hours.get(hour, 0) + 1
            except:
                pass
        
        return max(hours, key=hours.get) if hours else 0
    
    def generate_report(self) -> str:
        """Generate human-readable analytics report"""
        usage = self.get_usage_summary()
        commands = self.get_command_effectiveness()
        tasks = self.get_task_completion_rate()
        features = self.get_most_used_features()
        
        report = f"""
╔════════════════════════════════════════════════════════╗
║         J.A.R.V.I.S ANALYTICS REPORT                   ║
╚════════════════════════════════════════════════════════╝

📊 USAGE STATISTICS
  • Total Interactions (7 days): {usage['total_interactions']}
  • Daily Average: {usage['average_per_day']:.1f}
  • Most Active Hour: {usage['most_active_hour']:02d}:00
  • Avg Response Length: {usage['average_response_length']:.0f} chars

🎯 COMMAND EFFECTIVENESS
  • Total Commands: {commands['total_commands']}
  • Successful: {commands['successful']}
  • Success Rate: {commands['success_rate_percent']:.1f}%
  • Top Commands: {', '.join([c[0] for c in commands['top_commands']])}

✅ TASK MANAGEMENT
  • Total Tasks: {tasks['total_tasks']}
  • Completed: {tasks['completed']}
  • Pending: {tasks['pending']}
  • Completion Rate: {tasks['completion_rate_percent']:.1f}%

⭐ MOST USED FEATURES
  {chr(10).join([f"  {i+1}. {f}" for i, f in enumerate(features)])}

"""
        return report
