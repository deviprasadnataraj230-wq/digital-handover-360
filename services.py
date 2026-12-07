import re
from database import FIELDS
def readiness(h,tasks):
    checks=[(label,bool(h[key].strip())) for key,label in FIELDS.items()]
    checks += [('Pending activities recorded',bool(tasks)),('All open tasks have deadlines',all(t['due'] for t in tasks if not t['done']) and bool(tasks)),('High-priority open tasks have dependency notes',all(t['dependency'].strip() for t in tasks if not t['done'] and t['priority']=='High'))]
    return round(sum(v for _,v in checks)/len(checks)*100),[k for k,v in checks if not v],checks

def assistant_answer(h,tasks,question):
    q=question.lower(); score,gaps,_=readiness(h,tasks)
    if not q.strip(): return 'Ask about responsibilities, contacts, resources, pending tasks, risks or missing information.'
    if any(w in q for w in ['missing','risk','ready','score','gap']): return f'Readiness: {score}%. Missing: '+('; '.join(gaps) if gaps else 'No checklist gaps detected.')
    if any(w in q for w in ['task','pending','deadline','dependenc','activity','activities']):
        return '\n'.join(f"{t['title']} | {t['priority']} | due: {t['due'] or 'not recorded'} | dependency: {t['dependency'] or 'not recorded'}" for t in tasks if not t['done']) or 'No open tasks recorded.'
    for key,label in FIELDS.items():
        words={'responsibilities':['responsib','role','duties'],'procedures':['procedure','process','how'],'contacts':['contact','who','people'],'resources':['resource','document','link','file'],'lessons':['lesson','mistake','experience']}[key]
        if any(w in q for w in words): return f'{label}: '+(h[key] or 'Not recorded yet.')
    terms=set(re.findall(r'[a-z0-9]{3,}',q))-{'what','the','and','are','can','about','tell','this','with'}
    hits=[]
    for key,label in FIELDS.items():
        if terms & set(re.findall(r'[a-z0-9]{3,}',h[key].lower())): hits.append(f'{label}: {h[key]}')
    for t in tasks:
        if terms & set(re.findall(r'[a-z0-9]{3,}',(t['title']+' '+t['dependency']).lower())): hits.append(f"Task: {t['title']} — {t['dependency'] or 'no dependency recorded'}")
    return '\n'.join(hits) or 'No matching information in this handover. Ask the outgoing role holder to add it.'

def can_view(u,h): return u['role']=='admin' or u['id'] in (h['owner'],h['successor'])
def can_edit(u,h): return u['id']==h['owner'] and h['status']=='draft'
