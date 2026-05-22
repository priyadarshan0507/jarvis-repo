from datetime import datetime, date, timedelta
from database.db_manager import get_db
from actions.context_manager import ContextManager


def daily_briefing(parameters: dict, player=None) -> str:
    db = get_db()
    context = ContextManager()

    city = parameters.get('city')
    save_city = parameters.get('save_city', False)
    if save_city and isinstance(city, str) and city.strip():
        db.set_preference('home_city', city.strip())
        city = city.strip()

    if not city:
        city = db.get_preference('home_city', '') or ''

    if city:
        city = city.strip()

    today = date.today()
    tasks = db.get_pending_tasks()
    due_today = []
    upcoming = []
    for task in tasks:
        due_date = task.get('due_date')
        if due_date:
            try:
                due = datetime.fromisoformat(due_date).date()
                if due == today:
                    due_today.append(task)
                elif 0 < (due - today).days <= 7:
                    upcoming.append(task)
            except Exception:
                continue

    reminders = db.get_active_reminders()
    reminders_today = []
    for reminder in reminders:
        try:
            remind_time = datetime.fromisoformat(reminder.get('time'))
            if remind_time.date() == today:
                reminders_today.append(reminder)
        except Exception:
            continue

    topics = context.get_topics_summary()
    primary_topics = topics.get('primary_topics', [])[:5]

    lines = ["Morning briefing ready." if parameters.get('mode') != 'evening' else "Evening briefing ready."]

    if city:
        lines.append(f"Location: {city}. Use the weather_report tool for a live weather update.")
    else:
        lines.append("Location is not set yet. Say 'set my home city to <city>' to get weather summaries.")

    if due_today:
        lines.append(f"You have {len(due_today)} task(s) due today:")
        for task in due_today[:5]:
            title = task.get('title', 'Unnamed task')
            priority = task.get('priority', 'normal')
            if task.get('due_date'):
                lines.append(f"• {title} (priority: {priority}, due: {task.get('due_date')})")
            else:
                lines.append(f"• {title} (priority: {priority})")
    else:
        lines.append("No tasks are due today.")

    if upcoming:
        lines.append(f"You have {len(upcoming)} upcoming task(s) this week.")
    else:
        lines.append("No tasks are scheduled for the next 7 days.")

    if reminders_today:
        lines.append(f"You have {len(reminders_today)} reminder(s) for today:")
        for reminder in reminders_today[:3]:
            time_str = reminder.get('time')
            try:
                time_str = datetime.fromisoformat(time_str).strftime('%I:%M %p')
            except Exception:
                pass
            lines.append(f"• {reminder.get('text')} at {time_str}")
    else:
        lines.append("No active reminders for today.")

    if primary_topics:
        lines.append("Recent topics you asked about: " + ", ".join(primary_topics) + ".")
    else:
        lines.append("No recent topics were recorded yet.")

    pending = len(tasks)
    lines.append(f"Overall you have {pending} pending task(s). Prioritize the highest-value item first.")

    if parameters.get('include_tip', True):
        lines.append("Tip: ask 'what is my daily briefing' anytime to hear this summary again.")

    result = "\n".join(lines)
    print(f"[Briefing] {result}")
    if player:
        try:
            player.write_log(result)
        except Exception:
            pass
    return result
