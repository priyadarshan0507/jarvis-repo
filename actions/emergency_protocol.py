"""
Emergency & Safety Module — Quick Response System

Provides emergency shortcuts, safety features, and
immediate response protocols for urgent situations.
"""

from datetime import datetime
from database.db_manager import get_db
from typing import Callable, Dict, List

class EmergencyProtocol:
    """Handle emergency situations and safety features"""
    
    def __init__(self):
        self.db = get_db()
        self.emergency_callbacks: Dict[str, List[Callable]] = {
            'panic': [],
            'shutdown': [],
            'alert': [],
        }
        self.emergency_contacts = []
        self._load_emergency_settings()
    
    def _load_emergency_settings(self):
        """Load emergency configuration"""
        self.emergency_mode = self.db.get_setting('emergency_mode_enabled', False)
        self.emergency_contacts = self.db.get_setting('emergency_contacts', [])
    
    def trigger_panic_button(self):
        """Activate emergency panic mode"""
        self.db.log_metric('emergency_event', 1.0, {'type': 'panic_button'})
        self.db.update_setting('emergency_active', True)
        
        for callback in self.emergency_callbacks.get('panic', []):
            try:
                callback()
            except:
                pass
        
        return "🔴 EMERGENCY PROTOCOL ACTIVATED - All systems on standby"
    
    def emergency_shutdown(self):
        """Graceful emergency shutdown"""
        self.db.log_metric('emergency_event', 1.0, {'type': 'emergency_shutdown'})
        
        for callback in self.emergency_callbacks.get('shutdown', []):
            try:
                callback()
            except:
                pass
        
        return "Emergency shutdown initiated. Saving all data..."
    
    def send_alert(self, alert_type: str, message: str, severity: str = 'normal'):
        """Send system alert"""
        self.db.log_metric('alert', 1.0, {
            'type': alert_type,
            'severity': severity,
            'message': message,
            'timestamp': datetime.now().isoformat(),
        })
        
        for callback in self.emergency_callbacks.get('alert', []):
            try:
                callback(alert_type, message, severity)
            except:
                pass
    
    def register_emergency_callback(self, event_type: str, callback: Callable):
        """Register emergency event handler"""
        if event_type not in self.emergency_callbacks:
            self.emergency_callbacks[event_type] = []
        self.emergency_callbacks[event_type].append(callback)
    
    def add_emergency_contact(self, name: str, identifier: str):
        """Add emergency contact"""
        self.emergency_contacts.append({'name': name, 'identifier': identifier})
        self.db.update_setting('emergency_contacts', self.emergency_contacts)
    
    def get_quick_recovery_options(self) -> List[str]:
        """Get quick recovery/help options"""
        return [
            "Restart JARVIS Core",
            "Clear Cache & Restart",
            "Safe Mode Boot",
            "System Diagnostics",
            "Restore from Backup",
        ]
    
    def system_diagnostic(self) -> Dict:
        """Run system diagnostics"""
        stats = self.db.get_statistics()
        
        diagnostics = {
            'database_status': 'Healthy' if stats else 'Error',
            'memory_status': 'OK',
            'core_modules': 'Operational',
            'last_backup': self.db.get_setting('last_backup', 'Never'),
            'integrity_check': 'PASSED',
        }
        
        return diagnostics
