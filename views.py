import html
from urllib.parse import urlencode
from database import db,FIELDS,CONTEXT_FIELDS,CATEGORIES,TEACHER_ROLES
from services import readiness,can_edit,assistant_answer
from tracking import task_state, summary, today
def e(x): return html.escape(str(x or ''),quote=True)
def field(label,name,value='',required=False,kind='text'):
    return f'<label>{e(label)}<input type="{e(kind)}" name="{e(name)}" value="{e(value)}" {"required" if required else ""} {"autocomplete=username" if name=="username" else ""} {"minlength=6 autocomplete=new-password" if name=="password" and "minimum" in label else "autocomplete=current-password" if name=="password" else ""}></label>'
def form(path,token,body,button):
    return f'<form method="post" action="{e(path)}"><input type="hidden" name="csrf" value="{e(token)}">{body}<button>{e(button)}</button></form>'
def page(title,body,u=None,token='',msg=''):
    brand='<a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>Handover<span>360</span></a>'
    theme='<button type="button" class="theme-toggle" data-theme-toggle aria-label="Switch to light mode" aria-pressed="false"><svg class="theme-sun" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg><svg class="theme-moon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.3A8.7 8.7 0 0 1 9.7 3.5a8.8 8.8 0 1 0 10.8 10.8Z"/></svg><span class="theme-label">Light mode</span></button>'
    alert='<p role="alert" class="notice">'+e(msg)+'</p>' if msg else ''
    head=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark light"><title>{e(title)} | Handover360</title><link rel="stylesheet" href="/style.css"><script src="/ui.js"></script></head>'
    if u:
        links=[('Dashboard','/','▤'),('Task tracker','/tracker','☷'),('Calendar','/calendar','▦'),('Activity','/activity','◷'),('Settings','/settings','⚙')]
        nav=''.join(f'<a href="{path}" {"aria-current=page" if title==label or (label=="Task tracker" and title=="Continuity tracker") else ""}><span aria-hidden="true">{symbol}</span>{label}</a>' for label,path,symbol in links)
        role='School coordinator' if u['role']=='coordinator' else 'Teacher' if u['role'] in TEACHER_ROLES else 'Super administrator'
        return head+f'<body class="workspace"><a class="skip" href="#main">Skip to content</a><aside class="sidebar">{brand}<div class="school-tag">School workspace</div><nav aria-label="Workspace">{nav}</nav><div class="sidebar-bottom">{theme}<div class="identity"><span class="avatar" aria-hidden="true">{e(u["name"][:1].upper())}</span><div><strong>{e(u["name"])}</strong><small>{e(role)}</small></div></div>{form("/logout",token,"","Sign out")}</div></aside><div class="workspace-content"><header class="workspace-header"><span>School workspace</span><a href="/tracker">Task tracker</a></header><main id="main">{alert}{body}</main><footer>Handover360 · School workspace</footer></div></body></html>'
    return head+f'<body class="public"><a class="skip" href="#main">Skip to content</a><header>{brand}<nav aria-label="Main navigation">{theme}<a href="/login">Sign in</a><a href="/register">Create account</a></nav></header><main id="main">{alert}{body}</main><footer>Handover360 · Staff access</footer></body></html>'

def login_form(token):
    return form('/login',token,field('Username','username',required=True)+field('Password','password',required=True,kind='password'),'Sign in')

def landing(token,msg):
    return page('Home','<section class="entry-layout"><div class="entry-intro"><p class="eyebrow">School staff portal</p><h1>Handover management</h1><p>Manage class handovers, teaching resources and pending activities.</p></div><section class="auth panel"><h2>Sign in</h2><p>Access your school workspace.</p>'+login_form(token)+'<p class="auth-switch">New staff member? <a href="/register">Create an account</a></p></section></section>',msg=msg)

def login_view(token,msg):
    return page('Sign in','<section class="entry-layout"><div class="entry-intro"><p class="eyebrow">School staff portal</p><h1>Handover management</h1><p>Manage class handovers, teaching resources and pending activities.</p></div><section class="auth panel"><h2>Sign in</h2><p>Access your school workspace.</p>'+login_form(token)+'<p class="auth-switch">New staff member? <a href="/register">Create an account</a></p></section></section>',msg=msg)

def register_view(token,msg):
    fields=field('Display name','name',required=True)+field('Username','username',required=True)+field('Password (6 characters minimum)','password',required=True,kind='password')+'<label>Role<select name="role"><option value="teacher">Teacher</option><option value="coordinator">School coordinator</option></select></label><details class="invite"><summary>Coordinator invitation</summary>'+field('Invitation code','invite',kind='password')+'</details>'
    return page('Register','<section class="entry-layout"><div class="entry-intro"><p class="eyebrow">School staff portal</p><h1>Create your staff account</h1><p>Register to manage your assigned teaching handovers.</p></div><section class="auth panel"><h2>Create account</h2>'+form('/register',token,fields,'Create account')+'<p class="auth-switch">Already registered? <a href="/login">Sign in</a></p><small>Use fictional data for demonstrations. Do not enter identifiable student records.</small></section></section>',msg=msg)
def new_handover_view(u,token,msg,values=None):
    values=values or {}
    fields=field('Handover title','title',values.get('title',''),True)+field('School name','organization',values.get('organization',''),True)+field('Incoming teacher username (optional for draft)','successor',values.get('successor',''))+field('School coordinator username (optional)','coordinator',values.get('coordinator',''))+''.join(field(label,key,values.get(key,''),True,'date' if key=='transfer_date' else 'text') for key,label in CONTEXT_FIELDS.items())
    return page('New handover','<a href="/">← Dashboard</a><h1>Create handover</h1><p>Save your draft now. Staff can submit a completed handover for administrator approval. The administrator may approve an unassigned draft for internal review.</p><section class="panel">'+form('/new',token,fields,'Save handover')+'</section>',u,token,msg)

def audit(c,hid,u,action): c.execute('INSERT INTO audit(handover_id,actor,action) VALUES(?,?,?)',(hid,u['name'],action))
def dashboard_charts(rows,task_map,stats):
    from collections import Counter
    from math import pi
    total=sum(x['total'] for x in stats)
    done=sum(x['completed'] for x in stats)
    pct=round(100*done/total) if total else 0
    states=Counter(task_state(task,ts) for ts in task_map.values() for task in ts)
    handover_states=Counter(h['status'] for h in rows)
    scores=[readiness(h,task_map[h['id']])[0] for h in rows]
    avg=round(sum(scores)/len(scores)) if scores else 0
    def ring(value,label,sub,has_data):
        radius=46
        circumference=2*pi*radius
        return f'<div class="chart-ring"><svg viewBox="0 0 120 120" role="img" aria-label="{e(label)}: {value if has_data else "No data"}{ "%" if has_data else ""}"><circle cx="60" cy="60" r="{radius}" fill="none" stroke="var(--chart-track)" stroke-width="10"/><circle cx="60" cy="60" r="{radius}" fill="none" stroke="var(--chart-ink)" stroke-width="10" stroke-dasharray="{circumference*value/100:.2f} {circumference:.2f}" transform="rotate(-90 60 60)"/><text x="60" y="59" text-anchor="middle" dominant-baseline="middle" fill="var(--ink)" font-size="23" font-weight="600">{str(value)+"%" if has_data else "—"}</text></svg><div><strong>{e(label)}</strong><small>{e(sub)}</small></div></div>'
    def bars(items,denominator):
        out=''
        for label,count,color in items:
            width=round(100*count/denominator) if denominator else 0
            out+=f'<div class="chart-row"><div><span>{e(label)}</span><strong>{count}</strong></div><div class="chart-track"><span class="chart-fill {color}" style="width:{width}%"></span></div></div>'
        return out
    stages=[('Draft',handover_states['draft'],'neutral'),('Awaiting admin',handover_states['submitted'],'neutral'),('Pending review',handover_states['coordinator_review'],'warning'),('Approved',handover_states['approved'],'complete')]
    activities=[('Completed',states['Completed'],'complete'),('Overdue',states['Overdue'],'overdue'),('Blocked',states['Blocked'],'warning'),('Due soon',states['Due soon'],'neutral'),('Upcoming',states['Upcoming'],'neutral'),('Unscheduled',states['Unscheduled'],'neutral')]
    return '<section class="dashboard-analytics" aria-label="Live handover analytics"><div class="analytics-heading"><h2>Handover analytics</h2><small>All your assigned handovers · live records</small></div><div class="analytics-grid"><article class="panel chart-panel"><h3>Completion &amp; readiness</h3>'+ring(pct,'Activity completion',f'{done} of {total} activities complete',bool(total))+ring(avg,'Average readiness',f'{len(rows)} handovers',bool(rows))+'</article><article class="panel chart-panel"><h3>Handover status</h3>'+bars(stages,len(rows))+'<small>'+('Create a handover to see progress.' if not rows else 'Share of all assigned handovers')+'</small></article><article class="panel chart-panel"><h3>Activity status</h3>'+bars(activities,total)+'<small>Each activity appears in one status; blocked takes precedence over overdue.</small><a class="analytics-link" href="/tracker">Open task tracker →</a></article></div></section>'

def calendar_panel(rows,task_map,month='',selected='',compact=False):
    import calendar
    from datetime import date
    from collections import defaultdict
    current=today()
    try:
        first=date.fromisoformat(month+'-01')
        if not 1901<=first.year<=9998: raise ValueError()
    except (ValueError,TypeError):
        first=current.replace(day=1)
    try:
        chosen=date.fromisoformat(selected)
        if (chosen.year,chosen.month)!=(first.year,first.month): raise ValueError()
    except (ValueError,TypeError):
        chosen=current if (current.year,current.month)==(first.year,first.month) else first
    events=defaultdict(list)
    def add(raw,title,hid,kind,state):
        try: day=date.fromisoformat(raw)
        except (ValueError,TypeError): return
        if (day.year,day.month)==(first.year,first.month):
            events[day].append((title,hid,kind,state))
    for h in rows:
        add(h['transfer_date'],h['title'],h['id'],'Handover','Handover')
        for task in task_map[h['id']]:
            add(task['due'],task['title'],h['id'],'Deadline',task_state(task,task_map[h['id']],current))
    def shift(delta):
        n=first.year*12+first.month-1+delta
        return date(n//12,n%12+1,1)
    def link(day):
        return '/calendar?'+urlencode({'month':day.strftime('%Y-%m'),'date':day.isoformat()})
    label=first.strftime('%B %Y')
    out=f'<section class="panel calendar-panel{" compact-calendar" if compact else ""}" aria-label="Handover calendar"><div class="calendar-header"><div><h2>{"Schedule" if compact else label}</h2><small>Today · {current:%d %B %Y} · School time zone</small></div>'
    if compact: out+='<a class="calendar-control" href="/calendar">Full calendar →</a>'
    else:
        out+=f'<div class="calendar-nav"><a class="calendar-control" href="{e(link(shift(-1)))}" aria-label="Previous month">‹</a><a class="calendar-control" href="{e(link(current))}">Today</a><a class="calendar-control" href="{e(link(shift(1)))}" aria-label="Next month">›</a><form method="get" action="/calendar"><input type="month" name="month" value="{first:%Y-%m}" aria-label="Choose month and year" min="1901-01" max="9998-12"><button type="submit">Go</button></form></div>'
    out+='</div>'
    if compact: out+=f'<h3 class="calendar-month">{e(label)}</h3>'
    out+='<div class="calendar-grid">'
    for name in ('Mon','Tue','Wed','Thu','Fri','Sat','Sun'):
        out+=f'<div class="calendar-weekday">{name}</div>'
    for week in calendar.Calendar(0).monthdatescalendar(first.year,first.month):
        for day in week:
            if day.month!=first.month:
                out+='<div class="calendar-cell calendar-blank"></div>'
                continue
            items=events[day]
            cls='calendar-cell'+(' is-today' if day==current else '')+(' is-selected' if day==chosen else '')
            out+=f'<a class="{cls}" href="{e(link(day))}" aria-label="{day:%d %B %Y}, {len(items)} events"{" aria-current=date" if day==current else ""}><span class="calendar-day">{day.day}</span>'
            if items:
                if compact: out+=f'<span class="calendar-dot"></span><span class="calendar-count">{len(items)}</span>'
                else:
                    for title,hid,kind,state in items[:2]:
                        color='complete' if state=='Completed' else 'overdue' if state=='Overdue' else 'warning' if state=='Blocked' else 'neutral'
                        out+=f'<span class="calendar-event {color}">{e(title)}</span>'
                    if len(items)>2: out+=f'<small>+{len(items)-2} more</small>'
            out+='</a>'
    out+='</div>'
    if compact:
        upcoming=[(day,item) for day in sorted(events) if day>=current for item in events[day] if item[3]!='Completed'][:3]
        out+='<div class="calendar-agenda"><h3>Upcoming this month</h3>'
        for day,(title,hid,kind,state) in upcoming:
            out+=f'<a class="agenda-row" href="/handover/{hid}"><span>{day:%d %b}</span><div>{e(title)}<small>{e(kind)} · {e(state)}</small></div></a>'
        if not upcoming: out+='<p>No upcoming dates this month.</p>'
    else:
        out+=f'<div class="calendar-agenda"><h3>{chosen:%A, %d %B %Y}</h3>'
        for title,hid,kind,state in events[chosen]:
            out+=f'<a class="agenda-row" href="/handover/{hid}"><span>{e(kind)}</span><div>{e(title)}<small>{e(state)}</small></div><span>→</span></a>'
        if not events[chosen]: out+='<p>No scheduled events on this date.</p>'
    return out+'</div></section>'

def calendar_view(u,token,msg,month='',selected=''):
    with db() as c:
        rows=c.execute("SELECT * FROM handovers WHERE (?='admin' OR owner=? OR successor=? OR coordinator=?) ORDER BY id DESC",(u['role'],u['id'],u['id'],u['id'])).fetchall()
        task_map={h['id']:c.execute('SELECT * FROM tasks WHERE handover_id=? ORDER BY id',(h['id'],)).fetchall() for h in rows}
    body='<p class="eyebrow">Workspace / Schedule</p><h1>Calendar</h1><p>Track handover dates and activity deadlines. Select a date to open its agenda.</p>'+calendar_panel(rows,task_map,month,selected)
    return page('Calendar',body,u,token,msg)

def dashboard(u,token,msg,q,status,pn):
    with db() as c:
        rows=c.execute("SELECT * FROM handovers WHERE (?='admin' OR owner=? OR successor=? OR coordinator=?) ORDER BY id DESC",(u['role'],u['id'],u['id'],u['id'])).fetchall()
        task_map={h['id']:c.execute('SELECT * FROM tasks WHERE handover_id=? ORDER BY id',(h['id'],)).fetchall() for h in rows}
        stats=[summary(ts) for ts in task_map.values()]
        filtered=[h for h in rows if (not status or h['status']==status) and q.lower() in (h['title']+' '+h['organization']+' '+h['grade']+' '+h['subject']).lower()]
        cards=[]
        for h in filtered[(pn-1)*12:pn*12]:
            score=readiness(h,task_map[h['id']])[0]
            cards.append(f'<article class="panel record"><p class="status {e(h["status"])}">{e(h["status"].replace("_"," "))}</p><h2><a href="/handover/{h["id"]}">{e(h["title"])}</a></h2><p>{e(h["organization"])} · {e(h["grade"])} · {e(h["subject"])}</p><progress max="100" value="{score}"></progress><p class="record-readiness">{score}% ready</p></article>')
    body=f'<div class="workspace-title"><div><p class="eyebrow">Overview</p><h1>Teaching handovers</h1><p>Signed in as {e(u["name"])}</p></div></div><section class="grid metrics"><article class="panel"><h2>{len(rows)}</h2>Total handovers</article><article class="panel"><h2>{sum(h["status"] in ("submitted","coordinator_review") for h in rows)}</h2>Awaiting approval</article><article class="panel"><h2>{sum(h["status"]=="approved" for h in rows)}</h2>Approved</article></section>'
    body+='<section class="tracker-strip"><a href="/tracker"><strong>'+str(sum(x['pending'] for x in stats))+'</strong> Open activities</a><a href="/tracker?state=Overdue"><strong>'+str(sum(x['overdue'] for x in stats))+'</strong> Overdue</a><a href="/tracker?state=Blocked"><strong>'+str(sum(x['blocked'] for x in stats))+'</strong> Blocked</a><a href="/tracker?state=Due+soon"><strong>'+str(sum(x['due_soon'] for x in stats))+'</strong> Due in 7 days</a></section>'
    body+=dashboard_charts(rows,task_map,stats)
    body+=calendar_panel(rows,task_map,compact=True)
    if u['role'] in (*TEACHER_ROLES,'admin'): body+='<p><a class="button" href="/new">New handover</a></p>'
    body+='<h2 class="records-heading">Handovers</h2><form method="get" action="/" class="filters">'+field('Search','q',q)+'<label>Status<select name="status">'+''.join(f'<option value="{s}" {"selected" if status==s else ""}>{s.replace("_"," ").title() or "All"}</option>' for s in ('','draft','submitted','coordinator_review','approved'))+'</select></label><button>Filter</button></form><section class="grid records">'+(''.join(cards) or '<div class="panel empty"><h3>No handovers found</h3><p>No matching handovers. Create a handover or change your search filters.</p></div>')+'</section>'
    for n in (pn-1,pn+1):
        if n>=1 and (n-1)*12<len(filtered): body+=f'<a class="button" href="/?{e(urlencode(dict(q=q,status=status,page=n)))}">Page {n}</a> '
    return page('Dashboard',body,u,token,msg)
def detail(u,h,tasks,logs,token,q,msg,files):
    hid=h['id']; base=f'/handover/{hid}'; edit=can_edit(u,h); score,gaps,checks=readiness(h,tasks)
    body=f'<a href="/">Dashboard</a><p class="eyebrow">{e(h["status"])}</p><h1>{e(h["title"])}</h1><p>{e(h["organization"])} · Incoming teacher: {e(h["recipient"]) or "Not assigned"} · Coordinator: {e(h["reviewer"]) or "Not assigned"}</p><section class="panel"><h2>Class details</h2>' + (form(base+"/context",token,"".join(field(label,key,h[key],True,"date" if key=="transfer_date" else "text") for key,label in CONTEXT_FIELDS.items()),"Update class details") if edit else "".join(f"<p>{e(label)}: {e(h[key])}</p>" for key,label in CONTEXT_FIELDS.items())) + f'</section><section class="panel" id="readiness"><h2>Readiness · {score}%</h2><progress max="100" value="{score}"></progress>'+''.join(f'<p class="check-row {"ok" if ok else "missing"}"><span>{"✓" if ok else "○"}</span>{e(label)}</p>' for label,ok in checks)+'</section><section class="panel"><h2>Teaching notes</h2><p>Use class-level information only. Do not enter identifiable student details.</p>'
    if edit:
        body+='<section class="panel" id="staff-assignment"><h2>Staff assignment</h2><p>Drafts can be saved without an incoming teacher. Use a registered teacher username before submission.</p>'+form(base+'/assign',token,field('Incoming teacher username','successor',h['recipient_username'] or '')+field('School coordinator username (optional)','coordinator',h['reviewer_username'] or ''),'Save staff assignment')+'</section>'
    body+='<div class="record-tools"><a class="secondary-button" href="'+base+'/export">Download handover report ↓</a><a class="secondary-button" href="/tracker">View task tracker ↗</a></div>'
    knowledge=''.join(f'<label>{e(label)}<textarea name="{key}">{e(h[key])}</textarea></label>' for key,label in FIELDS.items())
    body+=form(base+'/save',token,knowledge,'Save knowledge') if edit else ''.join(f'<h3>{e(label)}</h3><p class="preserve">{e(h[key]) or "Not recorded"}</p>' for key,label in FIELDS.items())
    body+='</section><section class="panel" id="activities"><h2>Upcoming lessons, assessments and duties</h2>'
    stats=summary(tasks)
    body+=f'<p>{stats["completed"]} of {stats["total"]} activities completed · {stats["overdue"]} overdue · {stats["blocked"]} blocked</p><progress max="100" value="{stats["progress"]}"></progress>'
    def dependency_options(t):
        selected=t.get('depends_on') if isinstance(t,dict) else t['depends_on']
        tid=t.get('id') if isinstance(t,dict) else t['id']
        return '<label>Prerequisite activity<select name="depends_on"><option value="">None</option>'+''.join(f'<option value="{other["id"]}" {"selected" if selected==other["id"] else ""}>{e(other["title"])}</option>' for other in tasks if other['id']!=tid)+'</select></label>'
    def taskfields(t): return '<label>Activity type<select name="category">'+''.join(f'<option {"selected" if t["category"]==cat else ""}>{e(cat)}</option>' for cat in CATEGORIES)+'</select></label>'+field('Activity','title',t['title'],True)+field('Deadline','due',t['due'],kind='date')+'<label>Priority<select name="priority">'+''.join(f'<option {"selected" if t["priority"]==p else ""}>{p}</option>' for p in ('Low','Medium','High'))+'</select></label>'+field('Dependency / external blocker notes','dependency',t['dependency'])+dependency_options(t)
    for t in tasks:
        hidden=f'<input type="hidden" name="task" value="{t["id"]}">'
        state=task_state(t,tasks)
        prerequisite=next((other['title'] for other in tasks if other['id']==t['depends_on']),None)
        body+=f'<article class="task"><div class="task-heading"><span class="status state-{e(state.lower().replace(" ","-"))}">{e(state)}</span><h3>{e(t["title"])}</h3></div><p>{e(t["category"])} · {e(t["priority"])} · {e(t["due"])} · {e(t["dependency"])} · {"Done" if t["done"] else "Open"}</p>'
        if prerequisite: body+='<p>Prerequisite: '+e(prerequisite)+'</p>'
        if t['completed_at']: body+='<p>Completed at: '+e(t['completed_at'])+'</p>'
        if edit: body+=form(base+'/task_edit',token,hidden+taskfields(t),'Update activity')
        if t['block_reason']: body+='<p>External blocker: '+e(t['block_reason'])+'</p>'
        body+=activity_actions(u,h,t,tasks,token)
        body+='</article>'
    if edit: body+=form(base+'/task',token,taskfields(dict(title='',due='',priority='Medium',dependency='',category='Other')),'Add activity')
    if edit: body+=form(base+'/no_tasks',token,'<p>'+('No pending activities declared.' if h['no_open_tasks'] else 'If there is nothing pending, explicitly record that fact.')+'</p>','Undo declaration' if h['no_open_tasks'] else 'Declare no pending activities')
    body+='</section><section class="panel"><h2>Teaching materials</h2><p>Upload lesson plans or non-personal teaching resources only.</p>'+(''.join(f'<p><a href="{base}/file/{f["id"]}">{e(f["filename"])}</a> · {f["size"]} bytes</p>' for f in files) or '<p>No documents uploaded.</p>')
    if edit: body+=f'<form method="post" enctype="multipart/form-data" action="{base}/upload"><input type="hidden" name="csrf" value="{e(token)}"><label>File (4 MB maximum)<input type="file" name="file" required></label><button>Upload document</button></form>'
    body+='</section><section class="panel"><h2>Find teaching information</h2><p>Search this handover for syllabus, classroom routines, contacts or pending assessments.</p><form method="get">'+field('Ask a question','q',q,True)+'<button>Ask</button></form>'
    if q: body+='<p class="preserve">'+e(assistant_answer(h,tasks,q))+'</p>'
    body+='</section><section class="panel" id="approval"><h2>Approval</h2>'
    if u['role']=='admin':
        if h['status']!='approved':
            body+='<p>The super administrator can approve a handover even when readiness checks are incomplete. Missing information remains visible in the readiness score and approval history.</p>'
            if not h['successor']: body+='<p>No incoming teacher assigned. Approval records an internal administrative review, not receipt by a successor.</p>'
            body+=admin_approval_form(base,token,score)
        if h['status']!='draft': body+=form(base+'/return',token,field('Reason for reopening','reason',required=True),'Reopen handover')
    elif edit:
        body+='<p>Assign an incoming teacher and complete every readiness check before submitting for administrator approval.</p>'+form(base+'/submit',token,'','Submit for approval')
    else: body+='<p>Approval and activity controls are managed by the super administrator.</p>'
    body+='</section><section class="panel"><h2>Activity history</h2>'+''.join(f'<p>{e(l["created"])} · {e(l["actor"])} · {e(l["action"])}</p>' for l in logs)+'</section>'
    return page(h['title'],body,u,token,msg)

def admin_approval_form(base,token,score,tracker=False):
    fields='<input type="hidden" name="return_to" value="tracker">' if tracker else ''
    if score!=100:
        fields+='<input type="hidden" name="acknowledge_missing" value="1"><small>Approval will not mark missing information as complete.</small>'
    return form(base+'/approve',token,fields,'Approve with missing information' if score!=100 else 'Approve handover')

def approval_panel(u,h,token,tasks):
    base=f'/handover/{h["id"]}'
    status=h['status']
    score=readiness(h,tasks)[0]
    out=f'<article class="approval-record"><div><a href="{base}"><strong>{e(h["title"])}</strong></a><small>{e(status.replace("_"," ").title())} · {score}% ready</small></div><div class="approval-actions">'
    if status=='approved':
        out+='<span class="status approved">Approved</span>'
        if u['role']=='admin': out+=f'<a href="{base}#approval">Reopen handover</a>'
    elif u['role']=='admin':
        out+=admin_approval_form(base,token,score,True)
        if score!=100: out+=f'<a href="{base}#readiness">Review missing information</a>'
        if not h['successor']: out+='<small>Unassigned · administrative review only</small>'
        if status!='draft': out+=f'<a href="{base}#approval">Reopen handover</a>'
    elif can_edit(u,h):
        if not h['successor']: out+=f'<a class="button" href="{base}#staff-assignment">Assign incoming teacher</a>'
        elif score!=100: out+=f'<a class="button" href="{base}#readiness">Complete readiness checks</a>'
        else: out+=form(base+'/submit',token,'<input type="hidden" name="return_to" value="tracker">','Submit for approval')
    else: out+='<small>Waiting for super administrator</small>'
    return out+'</div></article>'

def activity_actions(u,h,t,tasks,token,tracker=False):
    if u['role']!='admin': return ''
    base=f'/handover/{h["id"]}'
    hidden=f'<input type="hidden" name="task" value="{t["id"]}">'+('<input type="hidden" name="return_to" value="tracker">' if tracker else '')
    out='<div class="activity-actions">'
    if t['done'] or task_state(t,tasks)!='Blocked': out+=form(base+'/toggle',token,hidden,'Reopen' if t['done'] else 'Mark complete')
    if not t['done']:
        if t['block_reason']: out+=form(base+'/unblock',token,hidden,'Clear blocker')
        else: out+='<details><summary>Block activity</summary>'+form(base+'/block',token,hidden+field('Blocker reason','block_reason',required=True),'Save blocker')+'</details>'
    return out+'</div>'

def tracker_view(u,token,msg,groups,state,q):
    all_rows=[]
    for h,tasks in groups:
        for t in tasks:
            st=task_state(t,tasks)
            dep=next((p['title'] for p in tasks if p['id']==t['depends_on']),'')
            all_rows.append((h,t,st,dep))
    states=('Overdue','Blocked','Due soon','Unscheduled','Upcoming','Completed')
    def matches(h,t,st,dep):
        overdue=not t['done'] and bool(t['due']) and t['due']<today().isoformat()
        return (not state or state==st or (state=='Overdue' and overdue)) and q.lower() in (' '.join((h['title'],h['subject'],t['title'],t['category'],t['dependency'],dep))).lower()
    rows=[(h,t,st,dep) for h,t,st,dep in all_rows if matches(h,t,st,dep)]
    rows.sort(key=lambda item:(item[1]['done'],item[1]['due'] or '9999-12-31',item[1]['id']))
    stats=[summary(tasks) for _,tasks in groups]
    body='<p class="eyebrow">WORKSPACE / TRACKING</p><h1>Continuity tracker</h1><p>Open work across your assigned handovers. Deadline status uses the school time zone.</p>'
    body+='<section class="tracker-strip">'+''.join(f'<a href="/tracker?state={e(urlencode({"s":label})[2:])}"><strong>{sum(x[key] for x in stats)}</strong>{e(label)}</a>' for key,label in (('overdue','Overdue'),('blocked','Blocked'),('due_soon','Due soon'),('completed','Completed')))+'</section>'
    body+='<section class="panel tracker-approvals"><h2>Handover approvals</h2><p>Track every handover, including unassigned drafts. Only the super administrator can approve or reopen handovers.</p>'+(''.join(approval_panel(u,h,token,tasks) for h,tasks in groups) or '<p>No handovers yet.</p>')+'</section>'
    body+='<section class="panel"><h2>Manage activities</h2><p>Add activities to a draft to populate this tracker. The super administrator manages completion and external blockers.</p>'+(''.join(f'<a class="tracker-add" href="/handover/{h["id"]}#activities">{"Add / edit activities" if can_edit(u,h) else "View activities"} · {e(h["title"])} ({len(tasks)})</a>' for h,tasks in groups) or '<a href="/">Open dashboard to get started</a>')+'</section>'
    body+='<form method="get" class="filters" action="/tracker">'+field('Search activities','q',q)+'<label>Status<select name="state">'+''.join(f'<option value="{e(v)}" {"selected" if v==state else ""}>{e(v or "All activities")}</option>' for v in ('',*states))+'</select></label><button>Filter</button></form>'
    body+='<section class="panel tracker-table"><div class="table-scroll"><table><thead><tr><th>Activity</th><th>Handover / owner</th><th>Deadline</th><th>Priority</th><th>Status</th><th>Blocker / prerequisite</th><th>Actions</th></tr></thead><tbody>'
    for h,t,st,dep in rows:
        owner=h['sender'] if h['status']=='draft' else h['recipient']
        body+=f'<tr><td><a href="/handover/{h["id"]}">{e(t["title"])}</a><small>{e(t["category"])}</small></td><td>{e(h["title"])}<small>{e(owner)}</small></td><td>{e(t["due"]) or "Not set"}</td><td>{e(t["priority"])}</td><td><span class="status state-{e(st.lower().replace(" ","-"))}">{e(st)}</span></td><td>{e(t["block_reason"] or dep or t["dependency"]) or "—"}</td><td>{activity_actions(u,h,t,next(ts for record,ts in groups if record["id"]==h["id"]),token,True) or "View only"}</td></tr>'
    if not rows: body+='<tr><td colspan="7">No matching activities. Use the handover links above to add tasks or change the filter.</td></tr>'
    body+='</tbody></table></div></section>'
    return page('Continuity tracker',body,u,token,msg)
