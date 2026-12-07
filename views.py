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
    nav='<a href="/login">Sign in</a><a href="/register">Register</a>' if not u else '<a href="/">Dashboard</a><a href="/tracker">Task tracker</a><a href="/activity">Activity</a><a href="/settings">Settings</a>'+form('/logout',token,'','Sign out')
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Handover360</title><link rel="stylesheet" href="/style.css"><script defer src="/ui.js"></script></head><body class="{"workspace" if u else "public"}"><a class="skip" href="#main">Skip to content</a><header><a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>Handover<span>360</span></a><nav aria-label="Main navigation">{nav}</nav></header><main id="main">{("<p role=alert class=notice>"+e(msg)+"</p>") if msg else ""}{body}</main><footer>Handover360 · Teaching continuity</footer></body></html>'
def landing(token,msg):
    body="""<section class="hero editorial">
      <div class="hero-copy"><p class="eyebrow">HANDOVER360 FOR SCHOOLS</p>
      <h1>Every class.<br><em>A clear next step.</em></h1>
      <p>Pass on the syllabus, upcoming assessments, lesson plans and classroom responsibilities to the next teacher.</p>
      <div class="hero-actions"><a class="button" href="/register">Open teacher workspace <span aria-hidden="true">↗</span></a><a class="secondary-button" href="#workflow">How it works <span aria-hidden="true">↓</span></a></div></div>
      <figure class="architecture"><svg viewBox="0 0 620 490" role="img" aria-labelledby="bridge-title"><title id="bridge-title">A bridge connecting the outgoing and incoming teacher</title>
      <defs><pattern id="paper-grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#546e84" stroke-opacity=".11"/></pattern><linearGradient id="deck" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f7f4e8"/><stop offset="1" stop-color="#c5d2d9"/></linearGradient><linearGradient id="side" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#234b68"/><stop offset="1" stop-color="#163043"/></linearGradient><linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#b4d7dd" stop-opacity=".8"/><stop offset="1" stop-color="#648ea3" stop-opacity=".4"/></linearGradient></defs>
      <rect width="620" height="490" fill="#dce5e6"/><rect width="620" height="490" fill="url(#paper-grid)"/>
      <path d="M46 371 314 455 580 315 313 231Z" fill="#a0b1ba" opacity=".25"/>
      <g stroke="#29485d" stroke-width="1.5" stroke-linejoin="round">
      <path d="M43 302 159 240 280 277 164 340Z" fill="#f2f0e6"/><path d="M43 302 164 340 164 372 43 333Z" fill="#738d9b"/><path d="M164 340 280 277 280 309 164 372Z" fill="url(#side)"/>
      <path d="M336 207 452 145 575 182 459 245Z" fill="#f2f0e6"/><path d="M336 207 459 245 459 277 336 239Z" fill="#738d9b"/><path d="M459 245 575 182 575 214 459 277Z" fill="url(#side)"/>
      <path d="M152 269 385 144 477 172 244 297Z" fill="url(#deck)"/><path d="M152 269 244 297 244 316 152 288Z" fill="#a2b6c0"/><path d="M244 297 477 172 477 191 244 316Z" fill="#365e76"/>
      <path d="M185 268 185 191 418 66 418 143" fill="none" stroke="#365e76" stroke-width="8"/><path d="M244 296 244 219 477 94 477 171" fill="none" stroke="#365e76" stroke-width="8"/>
      <path d="M185 191 418 66 477 94 244 219Z" fill="url(#glass)"/><path d="M244 219 477 94 477 171 244 296Z" fill="url(#glass)"/>
      <path d="M302 188V265M360 157V234M418 126V203" stroke="#365e76" stroke-width="3" fill="none"/>
      <path d="M105 280 151 255 188 266 142 291Z" fill="#df714a"/><path d="M105 280 142 291V310L105 299Z" fill="#ac4b31"/><path d="M142 291 188 266V285L142 310Z" fill="#c85f3c"/>
      <path d="M452 186 484 169 516 179 484 196Z" fill="#df714a"/><path d="M452 186 484 196V211L452 201Z" fill="#ac4b31"/><path d="M484 196 516 179V194L484 211Z" fill="#c85f3c"/>
      </g><g fill="none" stroke="#29485d" stroke-width="1.2"><path d="M111 256 78 181H25"/><path d="M338 156 321 96H225"/><path d="M491 173 544 103H600"/><path d="M47 417H573" stroke-dasharray="3 6"/></g>
      <g font-family="Arial,sans-serif" fill="#29485d"><text x="25" y="164" font-size="11" font-weight="bold">01 / RECORD</text><text x="25" y="177" font-size="10">Outgoing teacher</text><text x="225" y="79" font-size="11" font-weight="bold">02 / REVIEW</text><text x="225" y="92" font-size="10">Classroom continuity</text><text x="600" y="86" text-anchor="end" font-size="11" font-weight="bold">03 / RECEIVE</text><text x="600" y="99" text-anchor="end" font-size="10">Incoming teacher</text><text x="47" y="439" font-size="10" letter-spacing="2">CONTINUITY STUDY / 001</text><text x="573" y="439" text-anchor="end" font-size="10">H360</text></g></svg><figcaption>A complete teaching handover, from one teacher to the next.</figcaption></figure>
      </section>
      <section class="audience"><span>One record for</span><div>Syllabus coverage</div><div>Assessments</div><div>Lesson plans</div><div>Staff duties</div></section>
      <section id="workflow" class="workflow"><div class="section-heading"><div><p class="eyebrow">A CLEAR TRANSFER PROCESS</p><h2>Three steps.<br>No loose ends.</h2></div><p>Prepare a class handover, review what is incomplete, and send it to the incoming teacher.</p></div>
      <div class="workflow-list"><article><span>01</span><h3>Capture the work.</h3><p>Record the grade, subject, term, completed lessons and teaching materials.</p></article><article><span>02</span><h3>Check what's missing.</h3><p>Readiness checks highlight incomplete fields, outstanding activities and dependencies.</p></article><article><span>03</span><h3>Pass the responsibility.</h3><p>The incoming teacher reviews the record; an assigned school coordinator can give final approval.</p></article></div></section>
      <section class="closing"><div><p class="eyebrow">YOUR NEXT HANDOVER</p><h2>Ready for the next lesson.</h2></div><a class="button" href="/register">Create an account ↗</a></section>"""
    return page('Home',body,msg=msg)
def login_view(token,msg): return page('Sign in','<section class="auth panel"><p class="eyebrow">YOUR WORKSPACE</p><h1>Welcome back.</h1><p>Sign in to continue your knowledge transfer.</p>'+form('/login',token,field('Username','username',required=True)+field('Password','password',required=True,kind='password'),'Sign in')+'<a href="/register">Create account</a></section>',msg=msg)
def register_view(token,msg): return page('Register','<section class="auth panel"><p class="eyebrow">GET STARTED</p><h1>Create your account.</h1><p>Staff accounts only. Do not include student names, grades, medical details or other personal student records.</p>'+form('/register',token,field('Display name','name',required=True)+field('Username','username',required=True)+field('Password (6 characters minimum)','password',required=True,kind='password').replace('type="password"','type="password" minlength="6" autocomplete="new-password"')+'<label>Role<select name="role"><option value="teacher">Teacher</option><option value="coordinator">School coordinator</option></select></label>'+field('Coordinator invitation (only for coordinators)','invite',kind='password'),'Register')+'</section>',msg=msg)
def audit(c,hid,u,action): c.execute('INSERT INTO audit(handover_id,actor,action) VALUES(?,?,?)',(hid,u['name'],action))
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
    body=f'<p class="eyebrow">YOUR WORKSPACE</p><h1>Teaching handovers</h1><p>Signed in as {e(u["name"])}</p><section class="grid metrics"><article class="panel"><h2>{len(rows)}</h2>Total handovers</article><article class="panel"><h2>{sum(h["status"] in ("submitted","coordinator_review") for h in rows)}</h2>Awaiting approval</article><article class="panel"><h2>{sum(h["status"]=="approved" for h in rows)}</h2>Approved</article></section>'
    body+='<section class="tracker-strip"><a href="/tracker"><strong>'+str(sum(x['pending'] for x in stats))+'</strong> Open activities</a><a href="/tracker?state=Overdue"><strong>'+str(sum(x['overdue'] for x in stats))+'</strong> Overdue</a><a href="/tracker?state=Blocked"><strong>'+str(sum(x['blocked'] for x in stats))+'</strong> Blocked</a><a href="/tracker?state=Due+soon"><strong>'+str(sum(x['due_soon'] for x in stats))+'</strong> Due in 7 days</a></section>'
    if u['role'] in TEACHER_ROLES: body+='<p><a class="button" href="/new">New handover</a></p>'
    body+='<h2 class="records-heading">Handovers</h2><form method="get" action="/" class="filters">'+field('Search','q',q)+'<label>Status<select name="status">'+''.join(f'<option value="{s}" {"selected" if status==s else ""}>{s.replace("_"," ").title() or "All"}</option>' for s in ('','draft','submitted','coordinator_review','approved'))+'</select></label><button>Filter</button></form><section class="grid records">'+(''.join(cards) or '<div class="panel empty"><h3>No handovers found</h3><p>No matching handovers. Create a handover or change your search filters.</p></div>')+'</section>'
    for n in (pn-1,pn+1):
        if n>=1 and (n-1)*12<len(filtered): body+=f'<a class="button" href="/?{e(urlencode(dict(q=q,status=status,page=n)))}">Page {n}</a> '
    return page('Dashboard',body,u,token,msg)
def detail(u,h,tasks,logs,token,q,msg,files):
    hid=h['id']; base=f'/handover/{hid}'; edit=can_edit(u,h); score,gaps,checks=readiness(h,tasks)
    body=f'<a href="/">Dashboard</a><p class="eyebrow">{e(h["status"])}</p><h1>{e(h["title"])}</h1><p>{e(h["organization"])} · Incoming teacher: {e(h["recipient"])} · Coordinator: {e(h["reviewer"]) or "Not assigned"}</p><section class="panel"><h2>Class details</h2>' + (form(base+"/context",token,"".join(field(label,key,h[key],True,"date" if key=="transfer_date" else "text") for key,label in CONTEXT_FIELDS.items()),"Update class details") if edit else "".join(f"<p>{e(label)}: {e(h[key])}</p>" for key,label in CONTEXT_FIELDS.items())) + '</section><section class="panel"><h2>Readiness · {score}%</h2><progress max="100" value="{score}"></progress>'+''.join(f'<p class="check-row {"ok" if ok else "missing"}"><span>{"✓" if ok else "○"}</span>{e(label)}</p>' for label,ok in checks)+'</section><section class="panel"><h2>Teaching notes</h2><p>Use class-level information only. Do not enter identifiable student details.</p>'
    body+='<div class="record-tools"><a class="secondary-button" href="'+base+'/export">Download handover report ↓</a><a class="secondary-button" href="/tracker">View task tracker ↗</a></div>'
    knowledge=''.join(f'<label>{e(label)}<textarea name="{key}">{e(h[key])}</textarea></label>' for key,label in FIELDS.items())
    body+=form(base+'/save',token,knowledge,'Save knowledge') if edit else ''.join(f'<h3>{e(label)}</h3><p class="preserve">{e(h[key]) or "Not recorded"}</p>' for key,label in FIELDS.items())
    body+='</section><section class="panel"><h2>Upcoming lessons, assessments and duties</h2>'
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
        if edit or (u['id']==h['successor'] and h['status'] in ('submitted','coordinator_review','approved')): body+=form(base+'/toggle',token,hidden,'Reopen' if t['done'] else 'Mark complete')
        body+='</article>'
    if edit: body+=form(base+'/task',token,taskfields(dict(title='',due='',priority='Medium',dependency='',category='Other')),'Add activity')
    if edit: body+=form(base+'/no_tasks',token,'<p>'+('No pending activities declared.' if h['no_open_tasks'] else 'If there is nothing pending, explicitly record that fact.')+'</p>','Undo declaration' if h['no_open_tasks'] else 'Declare no pending activities')
    body+='</section><section class="panel"><h2>Teaching materials</h2><p>Upload lesson plans or non-personal teaching resources only.</p>'+(''.join(f'<p><a href="{base}/file/{f["id"]}">{e(f["filename"])}</a> · {f["size"]} bytes</p>' for f in files) or '<p>No documents uploaded.</p>')
    if edit: body+=f'<form method="post" enctype="multipart/form-data" action="{base}/upload"><input type="hidden" name="csrf" value="{e(token)}"><label>File (4 MB maximum)<input type="file" name="file" required></label><button>Upload document</button></form>'
    body+='</section><section class="panel"><h2>Find teaching information</h2><p>Search this handover for syllabus, classroom routines, contacts or pending assessments.</p><form method="get">'+field('Ask a question','q',q,True)+'<button>Ask</button></form>'
    if q: body+='<p class="preserve">'+e(assistant_answer(h,tasks,q))+'</p>'
    body+='</section><section class="panel"><h2>Approval</h2>'
    if edit: body+=form(base+'/submit',token,'','Submit for approval')
    if u['id']==h['successor'] and h['status']=='submitted': body+=form(base+'/approve',token,'','Accept teaching handover')+form(base+'/return',token,field('Revision reason','reason',required=True),'Request revision')
    if u['id']==h['coordinator'] and h['status']=='coordinator_review': body+=form(base+'/finalize',token,'','Give final school approval')+form(base+'/return',token,field('Revision reason','reason',required=True),'Request correction')
    body+='</section><section class="panel"><h2>Activity history</h2>'+''.join(f'<p>{e(l["created"])} · {e(l["actor"])} · {e(l["action"])}</p>' for l in logs)+'</section>'
    return page(h['title'],body,u,token,msg)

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
    body+='<form method="get" class="filters" action="/tracker">'+field('Search activities','q',q)+'<label>Status<select name="state">'+''.join(f'<option value="{e(v)}" {"selected" if v==state else ""}>{e(v or "All activities")}</option>' for v in ('',*states))+'</select></label><button>Filter</button></form>'
    body+='<section class="panel tracker-table"><div class="table-scroll"><table><thead><tr><th>Activity</th><th>Handover / owner</th><th>Deadline</th><th>Priority</th><th>Status</th><th>Prerequisite</th></tr></thead><tbody>'
    for h,t,st,dep in rows:
        owner=h['sender'] if h['status']=='draft' else h['recipient']
        body+=f'<tr><td><a href="/handover/{h["id"]}">{e(t["title"])}</a><small>{e(t["category"])}</small></td><td>{e(h["title"])}<small>{e(owner)}</small></td><td>{e(t["due"]) or "Not set"}</td><td>{e(t["priority"])}</td><td><span class="status state-{e(st.lower().replace(" ","-"))}">{e(st)}</span></td><td>{e(dep or t["dependency"]) or "—"}</td></tr>'
    if not rows: body+='<tr><td colspan="6">No matching activities. Add tasks in a teaching handover.</td></tr>'
    body+='</tbody></table></div></section>'
    return page('Continuity tracker',body,u,token,msg)
