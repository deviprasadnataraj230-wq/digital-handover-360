import re
from database import FIELDS, CONTEXT_FIELDS
from tracking import summary
def readiness(h,tasks):
    checks=[(label,bool(h[key].strip())) for key,label in FIELDS.items()]
    checks += [(label,bool(h[key].strip())) for key,label in CONTEXT_FIELDS.items()]
    checks += [('Pending school activities recorded or explicitly none',bool(tasks) or bool(h['no_open_tasks'])),('All open activities have deadlines',all(t['due'] for t in tasks if not t['done']) and (bool(tasks) or bool(h['no_open_tasks']))),('High-priority activities have dependency notes',all(t['dependency'].strip() or t['depends_on'] for t in tasks if not t['done'] and t['priority']=='High'))]
    return round(sum(v for _,v in checks)/len(checks)*100),[k for k,v in checks if not v],checks

def assistant_answer(h,tasks,question):
    q=question.lower(); score,gaps,_=readiness(h,tasks)
    if not q.strip(): return 'Ask about responsibilities, contacts, resources, pending tasks, risks or missing information.'
    if any(w in q for w in ['missing','risk','ready','score','gap']):
        stats=summary(tasks)
        return f'Readiness: {score}%. Missing: '+('; '.join(gaps) if gaps else 'No checklist gaps detected.')+f" Open activities: {stats['pending']}; overdue: {stats['overdue']}; blocked: {stats['blocked']}."
    if any(w in q for w in ['task','pending','deadline','dependenc','activity','activities']):
        return '\n'.join(f"{t['title']} | {t['priority']} | due: {t['due'] or 'not recorded'} | dependency: {t['dependency'] or 'not recorded'}" for t in tasks if not t['done']) or 'No open tasks recorded.'
    for key,label in FIELDS.items():
        words={'responsibilities':['responsib','role','duties','routine'],'procedures':['procedure','process','how','syllabus','chapter','lesson sequence'],'contacts':['contact','who','people'],'resources':['resource','document','link','file'],'lessons':['guidance','mistake','experience','classroom']}[key]
        if any(w in q for w in words): return f'{label}: '+(h[key] or 'Not recorded yet.')
    terms=set(re.findall(r'[a-z0-9]{3,}',q))-{'what','the','and','are','can','about','tell','this','with'}
    hits=[]
    for key,label in FIELDS.items():
        if terms & set(re.findall(r'[a-z0-9]{3,}',h[key].lower())): hits.append(f'{label}: {h[key]}')
    for t in tasks:
        if terms & set(re.findall(r'[a-z0-9]{3,}',(t['title']+' '+t['dependency']).lower())): hits.append(f"Task: {t['title']} — {t['dependency'] or 'no dependency recorded'}")
    return '\n'.join(hits) or 'No matching information in this handover. Ask the outgoing role holder to add it.'

def can_view(u,h): return u['role']=='admin' or u['id'] in (h['owner'],h['successor'],h['coordinator'])
def can_edit(u,h): return (u['role']=='admin' or u['id']==h['owner']) and h['status']=='draft'
