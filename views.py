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
    alert='<p role="alert" class="notice">'+e(msg)+'</p>' if msg else ''
    head=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>{e(title)} | Handover360</title><link rel="stylesheet" href="/style.css"><script defer src="/ui.js"></script></head>'
    if u:
        links=[('Dashboard','/','▤'),('Task tracker','/tracker','☷'),('Activity','/activity','◷'),('Settings','/settings','⚙')]
        nav=''.join(f'<a href="{path}" {"aria-current=page" if title==label or (label=="Task tracker" and title=="Continuity tracker") else ""}><span aria-hidden="true">{symbol}</span>{label}</a>' for label,path,symbol in links)
        role='School coordinator' if u['role']=='coordinator' else 'Teacher' if u['role'] in TEACHER_ROLES else 'Administrator'
        return head+f'<body class="workspace"><a class="skip" href="#main">Skip to content</a><aside class="sidebar">{brand}<div class="school-tag">School workspace</div><nav aria-label="Workspace">{nav}</nav><div class="sidebar-bottom"><div class="identity"><span class="avatar" aria-hidden="true">{e(u["name"][:1].upper())}</span><div><strong>{e(u["name"])}</strong><small>{e(role)}</small></div></div>{form("/logout",token,"","Sign out")}</div></aside><div class="workspace-content"><header class="workspace-header"><span>School workspace</span><a href="/tracker">Task tracker</a></header><main id="main">{alert}{body}</main><footer>Handover360 · School workspace</footer></div></body></html>'
    return head+f'<body class="public"><a class="skip" href="#main">Skip to content</a><header>{brand}<nav aria-label="Main navigation"><a href="/login">Sign in</a><a href="/register">Create account</a></nav></header><main id="main">{alert}{body}</main><footer>Handover360 · Staff access</footer></body></html>'

def artwork():
    # Original vector architectural study based on the SIT campus facade.
    # Keep real signage as editable Unicode text rather than photographic pixels.
    svg = """<svg viewBox="0 0 680 510" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="campus-title campus-desc">
      <title id="campus-title">Seshadripuram Institute of Technology</title>
      <desc id="campus-desc">Monochrome three-dimensional architectural study of the SIT building, with curved horizontal floor bands, continuous glazing, original Kannada and English signage, and the main entrance.</desc>
      <defs>
        <linearGradient id="sit-concrete" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ededed"/><stop offset=".32" stop-color="#c2c2c2"/><stop offset="1" stop-color="#727272"/></linearGradient>
        <linearGradient id="sit-edge" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#c7c7c7"/><stop offset=".78" stop-color="#e9e9e9"/><stop offset="1" stop-color="#616161"/></linearGradient>
        <linearGradient id="sit-glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#383838"/><stop offset=".46" stop-color="#151515"/><stop offset=".49" stop-color="#2e2e2e"/><stop offset="1" stop-color="#090909"/></linearGradient>
        <linearGradient id="sit-side" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#919191"/><stop offset="1" stop-color="#282828"/></linearGradient>
        <pattern id="sit-mullions" width="20" height="60" patternUnits="userSpaceOnUse"><path d="M1 0V60" stroke="#9a9a9a" stroke-opacity=".35" stroke-width=".7"/><path d="M3 0V60" stroke="#000" stroke-opacity=".65"/></pattern>
        <radialGradient id="sit-shadow"><stop stop-color="#777" stop-opacity=".16"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
      </defs>
      <rect width="680" height="510" fill="#000"/>
      <ellipse cx="338" cy="447" rx="319" ry="55" fill="url(#sit-shadow)"/>
      <g fill="none" stroke="#545454" stroke-width=".75" opacity=".65">
        <path d="M25 457 530 457 650 405 141 405ZM61 474 570 474 660 435M4 437 496 437 619 386M96 491 605 491"/>
        <path d="M55 457 171 405M120 457 236 405M185 457 301 405M250 457 366 405M315 457 431 405M380 457 496 405M445 457 561 405"/>
        <path d="M67 79V419M57 79H77M57 419H77M91 58H550M91 53V63M550 53V63" opacity=".55"/>
      </g>
      <path d="M85 423 525 442 639 389 189 376Z" fill="#292929" stroke="#666"/>
      <path d="M95 95 498 95Q548 95 570 126L630 150V384L538 422 95 398Z" fill="url(#sit-glass)" stroke="#777" stroke-width="1.1"/>
      <path d="M95 95H495Q546 95 570 126V401Q550 421 512 423L95 399Z" fill="url(#sit-mullions)" opacity=".75"/>
      <path d="M570 126 630 150V384L538 422 558 404Z" fill="#0d0d0d" stroke="#505050"/>
    """
    for n,y in enumerate((97,147,197,247,297,347,397)):
        depth=20 if n==0 else 16
        svg += f"""<g>
          <path d="M91 {y}L487 {y}Q537 {y} 558 {y+20}L630 {y+43}L630 {y+depth+43}L553 {y+depth+20}Q532 {y+depth} 486 {y+depth}L91 {y+depth}Z" fill="url(#sit-edge)" stroke="#aaaaaa" stroke-width=".7"/>
          <path d="M91 {y+depth}L486 {y+depth}Q532 {y+depth} 553 {y+depth+20}L630 {y+depth+43}L630 {y+depth+48}L552 {y+depth+25}Q530 {y+depth+5} 486 {y+depth+5}H91Z" fill="#383838"/>
          <path d="M558 {y+20}L630 {y+43}V{y+depth+43}L553 {y+depth+20}Z" fill="url(#sit-side)" opacity=".8"/>
          <path d="M92 {y+1}H486Q535 {y+1} 557 {y+21}L629 {y+44}" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width=".8"/>
          </g>"""
    svg += """<path d="M91 97 91 84Q92 77 111 75L483 75Q536 76 553 100L565 113L630 136V150L558 126Q537 97 487 97Z" fill="url(#sit-concrete)" stroke="#bdbdbd" stroke-width=".9"/>
      <path d="M95 84 487 84Q533 84 549 107" fill="none" stroke="#fff" stroke-opacity=".7"/>
      <text x="307" y="92" text-anchor="middle" font-family="Noto Sans Kannada, Tunga, Nirmala UI, sans-serif" font-size="13" font-weight="700" fill="#171717">ಶೇಷಾದ್ರಿಪುರಂ ಇನ್‌ಸ್ಟಿಟ್ಯೂಟ್ ಆಫ್ ಟೆಕ್ನಾಲಜಿ</text>
      <rect x="120" y="147" width="372" height="16" fill="#dedede"/>
      <text x="306" y="159" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" letter-spacing=".32" fill="#111">SESHADRIPURAM INSTITUTE OF TECHNOLOGY</text>
      <g transform="translate(307 306)"><circle r="11" fill="#292929" stroke="#ddd" stroke-width="2"/><circle r="8" fill="none" stroke="#b5b5b5" stroke-width=".8"/><text x="0" y="4" text-anchor="middle" font-size="10" font-family="Georgia, serif" fill="#fff">S</text></g>
      <g stroke="#999" stroke-width=".8">
        <path d="M213 370 365 370 405 352 253 352Z" fill="#c4c4c4"/>
        <path d="M213 370 365 370V423H213Z" fill="#a1a1a1"/>
        <path d="M365 370 405 352V402L365 423Z" fill="#555"/>
        <path d="M234 383H343V423H234Z" fill="#111"/>
        <path d="M234 383 257 372H365L343 383Z" fill="#444"/>
        <path d="M234 423 343 423 361 430H222ZM222 430H361L374 437H210Z" fill="#6c6c6c"/>
      </g>
      <g fill="none" stroke="#838383" stroke-width=".8"><path d="M99 99L40 69H17M558 126 614 94H666M405 372 450 461H627"/><path d="M95 418H198M424 418H535"/></g>
      <g font-family="Arial, sans-serif" font-size="9" letter-spacing="1.4" fill="#aaa"><text x="17" y="61">CURVED FACADE</text><text x="663" y="86" text-anchor="end">GLAZING</text><text x="627" y="453" text-anchor="end">MAIN ENTRANCE</text><text x="31" y="499">SIT / ARCHITECTURAL STUDY</text><text x="650" y="499" text-anchor="end">01 — ELEVATION</text></g>
      <g stroke="#aaa" stroke-width=".8" fill="#000"><circle cx="99" cy="99" r="2.5"/><circle cx="558" cy="126" r="2.5"/><circle cx="405" cy="372" r="2.5"/></g>
      </svg>"""
    return '<figure class="entry-art campus-art">'+svg+'<figcaption>Seshadripuram Institute of Technology</figcaption></figure>'

def login_form(token):
    return form('/login',token,field('Username','username',required=True)+field('Password','password',required=True,kind='password'),'Sign in')

def landing(token,msg):
    return page('Home','<section class="entry-layout"><div class="entry-intro"><p class="eyebrow">School staff portal</p><h1>Handover management</h1><p>Manage class handovers, teaching resources and pending activities.</p>'+artwork()+'</div><section class="auth panel"><h2>Sign in</h2><p>Access your school workspace.</p>'+login_form(token)+'<p class="auth-switch">New staff member? <a href="/register">Create an account</a></p></section></section>',msg=msg)

def login_view(token,msg):
    return page('Sign in','<section class="entry-layout"><div class="entry-intro"><p class="eyebrow">School staff portal</p><h1>Handover management</h1><p>Manage class handovers, teaching resources and pending activities.</p>'+artwork()+'</div><section class="auth panel"><h2>Sign in</h2><p>Access your school workspace.</p>'+login_form(token)+'<p class="auth-switch">New staff member? <a href="/register">Create an account</a></p></section></section>',msg=msg)

def register_view(token,msg):
    fields=field('Display name','name',required=True)+field('Username','username',required=True)+field('Password (6 characters minimum)','password',required=True,kind='password')+'<label>Role<select name="role"><option value="teacher">Teacher</option><option value="coordinator">School coordinator</option></select></label><details class="invite"><summary>Coordinator invitation</summary>'+field('Invitation code','invite',kind='password')+'</details>'
    return page('Register','<section class="entry-layout"><div class="entry-intro"><p class="eyebrow">School staff portal</p><h1>Create your staff account</h1><p>Register to manage your assigned teaching handovers.</p>'+artwork()+'</div><section class="auth panel"><h2>Create account</h2>'+form('/register',token,fields,'Create account')+'<p class="auth-switch">Already registered? <a href="/login">Sign in</a></p><small>Use fictional data for demonstrations. Do not enter identifiable student records.</small></section></section>',msg=msg)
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
    body=f'<div class="workspace-title"><div><p class="eyebrow">Overview</p><h1>Teaching handovers</h1><p>Signed in as {e(u["name"])}</p></div></div><section class="grid metrics"><article class="panel"><h2>{len(rows)}</h2>Total handovers</article><article class="panel"><h2>{sum(h["status"] in ("submitted","coordinator_review") for h in rows)}</h2>Awaiting approval</article><article class="panel"><h2>{sum(h["status"]=="approved" for h in rows)}</h2>Approved</article></section>'
    body+='<section class="tracker-strip"><a href="/tracker"><strong>'+str(sum(x['pending'] for x in stats))+'</strong> Open activities</a><a href="/tracker?state=Overdue"><strong>'+str(sum(x['overdue'] for x in stats))+'</strong> Overdue</a><a href="/tracker?state=Blocked"><strong>'+str(sum(x['blocked'] for x in stats))+'</strong> Blocked</a><a href="/tracker?state=Due+soon"><strong>'+str(sum(x['due_soon'] for x in stats))+'</strong> Due in 7 days</a></section>'
    if u['role'] in TEACHER_ROLES: body+='<p><a class="button" href="/new">New handover</a></p>'
    body+='<h2 class="records-heading">Handovers</h2><form method="get" action="/" class="filters">'+field('Search','q',q)+'<label>Status<select name="status">'+''.join(f'<option value="{s}" {"selected" if status==s else ""}>{s.replace("_"," ").title() or "All"}</option>' for s in ('','draft','submitted','coordinator_review','approved'))+'</select></label><button>Filter</button></form><section class="grid records">'+(''.join(cards) or '<div class="panel empty"><h3>No handovers found</h3><p>No matching handovers. Create a handover or change your search filters.</p></div>')+'</section>'
    for n in (pn-1,pn+1):
        if n>=1 and (n-1)*12<len(filtered): body+=f'<a class="button" href="/?{e(urlencode(dict(q=q,status=status,page=n)))}">Page {n}</a> '
    return page('Dashboard',body,u,token,msg)
def detail(u,h,tasks,logs,token,q,msg,files):
    hid=h['id']; base=f'/handover/{hid}'; edit=can_edit(u,h); score,gaps,checks=readiness(h,tasks)
    body=f'<a href="/">Dashboard</a><p class="eyebrow">{e(h["status"])}</p><h1>{e(h["title"])}</h1><p>{e(h["organization"])} · Incoming teacher: {e(h["recipient"])} · Coordinator: {e(h["reviewer"]) or "Not assigned"}</p><section class="panel"><h2>Class details</h2>' + (form(base+"/context",token,"".join(field(label,key,h[key],True,"date" if key=="transfer_date" else "text") for key,label in CONTEXT_FIELDS.items()),"Update class details") if edit else "".join(f"<p>{e(label)}: {e(h[key])}</p>" for key,label in CONTEXT_FIELDS.items())) + f'</section><section class="panel"><h2>Readiness · {score}%</h2><progress max="100" value="{score}"></progress>'+''.join(f'<p class="check-row {"ok" if ok else "missing"}"><span>{"✓" if ok else "○"}</span>{e(label)}</p>' for label,ok in checks)+'</section><section class="panel"><h2>Teaching notes</h2><p>Use class-level information only. Do not enter identifiable student details.</p>'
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
