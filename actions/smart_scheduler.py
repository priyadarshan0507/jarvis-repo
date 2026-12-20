"""
Smart Scheduler Module — Task Automation & Reminders

Handles recurring tasks, smart scheduling, and 
automatic reminders based on context and user patterns.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Callable, Optional
from database.db_manager import get_db
import threading
import time

class SmartScheduler:
    """Manages task scheduling and automation"""
    
    def __init__(self):
        self.db = get_db()
        self.running = False
        self.scheduler_thread = None
        self.callbacks: Dict[str, List[Callable]] = {}
    
    def start(self):
        """Start the scheduler"""
        if not self.running:
            self.running = True
            self.scheduler_thread = threading.Thread(target=self._run, daemon=True)
            self.scheduler_thread.start()
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
    
    def _run(self):
        """Main scheduler loop"""
        while self.running:
            try:
                self._check_reminders()
                self._check_recurring_tasks()
                self._check_scheduled_tasks()
            except Exception as e:
                print(f"Scheduler error: {e}")
                import traceback
                traceback.print_exc()
            
            time.sleep(60)  # Check every minute
    
    def _check_reminders(self):
        """Check and trigger active reminders"""
        reminders = self.db.get_active_reminders()
        now = datetime.now()
        
        for reminder in reminders:
            try:
                reminder_time = datetime.fromisoformat(reminder.get('time'))
                if now >= reminder_time:
                    self._trigger_reminder(reminder)
            except:
                pass
    
    def _check_recurring_tasks(self):
        """Handle recurring task scheduling"""
        tasks = self.db.get_all_tasks()
        
        for task in tasks:
            if task.get('recurring') and not task.get('completed'):
                last_triggered = task.get('last_triggered')
                if self._should_trigger_recurring(task.get('recurring'), last_triggered):
                    self._trigger_task(task)
    
    def _check_scheduled_tasks(self):
        """Handle scheduled task execution"""
        tasks = self.db.get_pending_tasks()
        now = datetime.now()
        
        for task in tasks:
            due_date = task.get('due_date')
            if due_date:
                try:
                    due = datetime.fromisoformat(due_date)
                    if now >= due:
                        self._execute_task(task)
                except:
                    pass
    
    def _trigger_reminder(self, reminder: Dict):
        """Trigger a reminder"""
        text = reminder.get('text', 'Reminder!')
        callbacks = self.callbacks.get('reminder', [])
        for cb in callbacks:
            try:
                cb(text)
            except:
                pass
    
    def _trigger_task(self, task: Dict):
        """Trigger a task"""
        callbacks = self.callbacks.get('task', [])
        for cb in callbacks:
            try:
                cb(task)
            except:
                pass
        try:
            if task.get('id'):
                self.db.update_task(task['id'], {'last_triggered': datetime.now().isoformat()})
        except Exception:
            pass
    
    def _execute_task(self, task: Dict):
        """Execute a scheduled task"""
        action = task.get('action', '')
        callbacks = self.callbacks.get('execute_task', [])
        for cb in callbacks:
            try:
                cb(task, action)
            except:
                pass
    
    def _should_trigger_recurring(self, frequency: str, last_triggered: Optional[str]) -> bool:
        """Determine if recurring task should trigger"""
        if not last_triggered:
            return True
        
        try:
            last = datetime.fromisoformat(last_triggered)
            now = datetime.now()
            
            if frequency == 'daily':
                return (now - last).days >= 1
            elif frequency == 'weekly':
                return (now - last).days >= 7
            elif frequency == 'monthly':
                return (now - last).days >= 30
            elif frequency == 'hourly':
                return (now - last).seconds >= 3600
        except:
            pass
        
        return False
    
    def register_callback(self, event_type: str, callback: Callable):
        """Register a callback for an event"""
        if event_type not in self.callbacks:
            self.callbacks[event_type] = []
        self.callbacks[event_type].append(callback)
    
    def schedule_task(self, title: str, description: str, due_date: str, priority: str = 'normal') -> int:
        """Schedule a new task"""
        return self.db.add_task(title, description, priority, due_date)
    
    def schedule_recurring(self, title: str, frequency: str, action: str = '') -> int:
        """Schedule a recurring task"""
        task_id = self.db.add_task(title, f"Recurring: {frequency}", 'normal')
        self.db.update_task(task_id, {'recurring': frequency, 'action': action})
        return task_id
