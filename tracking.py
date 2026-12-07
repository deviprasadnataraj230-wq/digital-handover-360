"""Deterministic activity tracking and dependency validation."""
from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo
import os

def today():
    try: return datetime.now(ZoneInfo(os.environ.get('HANDOVER_TIMEZONE','Asia/Kolkata'))).date()
    except Exception: return datetime.now(timezone.utc).date()

def dependency_valid(tasks,task_id,dependency_id):
    if not dependency_id: return True
    by_id={t['id']:t for t in tasks}
    seen={task_id} if task_id else set()
    current=dependency_id
    while current:
        if current in seen or current not in by_id: return False
        seen.add(current)
        current=by_id[current]['depends_on']
    return True

def task_state(task,tasks,day=None):
    if task['done']: return 'Completed'
    if task['block_reason']: return 'Blocked'
    if task['depends_on']:
        prior=next((t for t in tasks if t['id']==task['depends_on']),None)
        if not prior or not prior['done']: return 'Blocked'
    day=day or today()
    try: due=date.fromisoformat(task['due'])
    except (ValueError,TypeError): return 'Unscheduled'
    if due<day: return 'Overdue'
    if due<=day+timedelta(days=7): return 'Due soon'
    return 'Upcoming'

def summary(tasks,day=None):
    day=day or today()
    states=[task_state(t,tasks,day) for t in tasks]
    overdue=0
    for t in tasks:
        try: overdue+=int(not t['done'] and date.fromisoformat(t['due'])<day)
        except (ValueError,TypeError): pass
    completed=states.count('Completed')
    return dict(total=len(tasks),completed=completed,pending=len(tasks)-completed,overdue=overdue,blocked=states.count('Blocked'),due_soon=states.count('Due soon'),unscheduled=states.count('Unscheduled'),progress=round(100*completed/len(tasks)) if tasks else 0)
