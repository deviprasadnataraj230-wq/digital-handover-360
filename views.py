import html
from urllib.parse import urlencode
from database import db,FIELDS
from services import readiness,can_edit,assistant_answer
def e(x): return html.escape(str(x or ''),quote=True)
def field(label,name,value='',required=False,kind='text'):
    return f'<label>{e(label)}<input type="{e(kind)}" name="{e(name)}" value="{e(value)}" {"required" if required else ""}></label>'
def form(path,token,body,button):
    return f'<form method="post" action="{e(path)}"><input type="hidden" name="csrf" value="{e(token)}">{body}<button>{e(button)}</button></form>'
def page(title,body,u=None,token='',msg=''):
    nav='<a href="/login">Sign in</a><a href="/register">Register</a>' if not u else '<a href="/">Dashboard</a><a href="/activity">Activity</a><a href="/settings">Settings</a>'+form('/logout',token,'','Sign out')
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Handover360</title><link rel="stylesheet" href="/style.css"><script defer src="/ui.js"></script></head><body><header><a class="brand" href="/">Handover<span>360</span></a><nav>{nav}</nav></header><main>{("<p role=alert class=notice>"+e(msg)+"</p>") if msg else ""}{body}</main><footer>Handover360 · Knowledge continuity</footer></body></html>'
def landing(token,msg): return page('Home','<section class="hero"><div><p class="eyebrow">KNOWLEDGE CONTINUITY PLATFORM</p><h1>People move on.<br>Knowledge stays.</h1><p>Transfer responsibilities, documents and pending activities with confidence.</p><a class="button" href="/register">Create your account</a> <a href="/login">Sign in</a></div><div class="orb" aria-hidden="true"></div></section><section class="grid"><article class="panel"><h2>Capture</h2>Preserve operational knowledge.</article><article class="panel"><h2>Verify</h2>Identify missing information.</article><article class="panel"><h2>Transfer</h2>Track successor approval.</article></section>',msg=msg)
def login_view(token,msg): return page('Sign in','<section class="auth panel"><h1>Welcome back</h1>'+form('/login',token,field('Username','username',required=True)+field('Password','password',required=True,kind='password'),'Sign in')+'<a href="/register">Create account</a></section>',msg=msg)
def register_view(token,msg): return page('Register','<section class="auth panel"><h1>Create account</h1>'+form('/register',token,field('Display name','name',required=True)+field('Username','username',required=True)+field('Password (12 characters minimum)','password',required=True,kind='password')+'<label>Role<select name="role"><option value="outgoing">Outgoing role holder</option><option value="successor">Successor</option></select></label>','Register')+'</section>',msg=msg)
def audit(c,hid,u,action): c.execute('INSERT INTO audit(handover_id,actor,action) VALUES(?,?,?)',(hid,u['name'],action))
def dashboard(u,token,msg,q,status,pn):
    with db() as c:
        rows=c.execute("SELECT * FROM handovers WHERE (?='admin' OR owner=? OR successor=?) ORDER BY id DESC",(u['role'],u['id'],u['id'])).fetchall()
        filtered=[h for h in rows if (not status or h['status']==status) and q.lower() in (h['title']+' '+h['organization']).lower()]
        cards=[]
        for h in filtered[(pn-1)*12:pn*12]:
            score=readiness(h,c.execute('SELECT * FROM tasks WHERE handover_id=?',(h['id'],)).fetchall())[0]
            cards.append(f'<article class="panel"><p class="eyebrow">{e(h["status"])}</p><h2><a href="/handover/{h["id"]}">{e(h["title"])}</a></h2><p>{e(h["organization"])}</p><progress max="100" value="{score}"></progress><p>{score}% ready</p></article>')
    body=f'<p class="eyebrow">YOUR WORKSPACE</p><h1>Welcome, {e(u["name"])}</h1><section class="grid"><article class="panel"><h2>{len(rows)}</h2>Total handovers</article><article class="panel"><h2>{sum(h["status"]=="submitted" for h in rows)}</h2>Awaiting approval</article><article class="panel"><h2>{sum(h["status"]=="approved" for h in rows)}</h2>Approved</article></section>'
    if u['role']=='outgoing': body+='<p><a class="button" href="/new">New handover</a></p>'
    body+='<form method="get" action="/" class="filters">'+field('Search','q',q)+'<label>Status<select name="status">'+''.join(f'<option value="{s}" {"selected" if status==s else ""}>{s or "All"}</option>' for s in ('','draft','submitted','approved'))+'</select></label><button>Filter</button></form><section class="grid">'+(''.join(cards) or '<p>No matching handovers.</p>')+'</section>'
    for n in (pn-1,pn+1):
        if n>=1 and (n-1)*12<len(filtered): body+=f'<a class="button" href="/?{e(urlencode(dict(q=q,status=status,page=n)))}">Page {n}</a> '
    return page('Dashboard',body,u,token,msg)
def detail(u,h,tasks,logs,token,q,msg,files):
    hid=h['id']; base=f'/handover/{hid}'; edit=can_edit(u,h); score,gaps,checks=readiness(h,tasks)
    body=f'<a href="/">Dashboard</a><p class="eyebrow">{e(h["status"])}</p><h1>{e(h["title"])}</h1><p>{e(h["organization"])} · Successor: {e(h["recipient"])}</p><section class="panel"><h2>Readiness · {score}%</h2><progress max="100" value="{score}"></progress>'+''.join(f'<p>{"Complete" if ok else "Missing"} — {e(label)}</p>' for label,ok in checks)+'</section><section class="panel"><h2>Operational knowledge</h2>'
    knowledge=''.join(f'<label>{e(label)}<textarea name="{key}">{e(h[key])}</textarea></label>' for key,label in FIELDS.items())
    body+=form(base+'/save',token,knowledge,'Save knowledge') if edit else ''.join(f'<h3>{e(label)}</h3><p class="preserve">{e(h[key]) or "Not recorded"}</p>' for key,label in FIELDS.items())
    body+='</section><section class="panel"><h2>Activities and dependencies</h2>'
    def taskfields(t): return field('Activity','title',t['title'],True)+field('Deadline','due',t['due'],kind='date')+'<label>Priority<select name="priority">'+''.join(f'<option {"selected" if t["priority"]==p else ""}>{p}</option>' for p in ('Low','Medium','High'))+'</select></label>'+field('Dependency','dependency',t['dependency'])
    for t in tasks:
        hidden=f'<input type="hidden" name="task" value="{t["id"]}">'
        body+=f'<article class="task"><h3>{e(t["title"])}</h3><p>{e(t["priority"])} · {e(t["due"])} · {e(t["dependency"])} · {"Done" if t["done"] else "Open"}</p>'
        if edit: body+=form(base+'/task_edit',token,hidden+taskfields(t),'Update activity')
        if edit or (u['id']==h['successor'] and h['status'] in ('submitted','approved')): body+=form(base+'/toggle',token,hidden,'Reopen' if t['done'] else 'Mark complete')
        body+='</article>'
    if edit: body+=form(base+'/task',token,taskfields(dict(title='',due='',priority='Medium',dependency='')),'Add activity')
    body+='</section><section class="panel"><h2>Documents</h2>'+(''.join(f'<p><a href="{base}/file/{f["id"]}">{e(f["filename"])}</a> · {f["size"]} bytes</p>' for f in files) or '<p>No documents uploaded.</p>')
    if edit: body+=f'<form method="post" enctype="multipart/form-data" action="{base}/upload"><input type="hidden" name="csrf" value="{e(token)}"><label>File (5 MB maximum)<input type="file" name="file" required></label><button>Upload document</button></form>'
    body+='</section><section class="panel"><h2>Knowledge assistant</h2><p>Record-based answers, not generative AI.</p><form method="get">'+field('Ask a question','q',q,True)+'<button>Ask</button></form>'
    if q: body+='<p class="preserve">'+e(assistant_answer(h,tasks,q))+'</p>'
    body+='</section><section class="panel"><h2>Approval</h2>'
    if edit: body+=form(base+'/submit',token,'','Submit for approval')
    if u['id']==h['successor'] and h['status']=='submitted': body+=form(base+'/approve',token,'','Approve handover')+form(base+'/return',token,field('Revision reason','reason',required=True),'Request revision')
    body+='</section><section class="panel"><h2>Activity history</h2>'+''.join(f'<p>{e(l["created"])} · {e(l["actor"])} · {e(l["action"])}</p>' for l in logs)+'</section>'
    return page(h['title'],body,u,token,msg)
