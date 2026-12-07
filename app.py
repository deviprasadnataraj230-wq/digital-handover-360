"""Handover360: premium local web application. Python 3.10+, no external packages."""
import html, os, sqlite3, secrets, hashlib, hmac, re, time, json
from email.parser import BytesParser
from email.policy import default
from urllib.parse import quote
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit, urlencode
from http.cookies import SimpleCookie
from contextlib import contextmanager

from database import ROOT, DEMO, SECURE, FIELDS, CONTEXT_FIELDS, TEACHER_ROLES, CATEGORIES, db, init_db, password_hash
from services import readiness, can_view, can_edit
from tracking import dependency_valid, task_state, summary
from views import page, landing, login_view, register_view, dashboard, detail, field, form, e, audit, tracker_view, calendar_view, new_handover_view
class Handler(BaseHTTPRequestHandler):
    def new_session(self,user=None):
        self.sid=secrets.token_urlsafe(32); self.s={'user_id':user,'csrf':secrets.token_urlsafe(24),'expires':time.time()+28800}
        with db() as c: c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(hashlib.sha256(self.sid.encode()).hexdigest(),user,self.s['csrf'],self.s['expires']))
    def rotate(self,user=None):
        with db() as c: c.execute('DELETE FROM sessions WHERE token_hash=?',(hashlib.sha256(self.sid.encode()).hexdigest(),))
        self.new_session(user)
    def session(self):
        cookie=SimpleCookie()
        try: cookie.load(self.headers.get('Cookie',''))
        except Exception: pass
        sid=cookie.get('handover_session'); self.sid=sid.value if sid else ''
        with db() as c:
            c.execute('DELETE FROM sessions WHERE expires<?',(time.time(),))
            self.s=c.execute('SELECT * FROM sessions WHERE token_hash=?',(hashlib.sha256(self.sid.encode()).hexdigest(),)).fetchone()
        if not self.s: self.new_session()
        with db() as c: self.u=c.execute('SELECT * FROM users WHERE id=?',(self.s['user_id'],)).fetchone() if self.s['user_id'] else None
    def cookie(self):
        return f'handover_session={self.sid}; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800'+('; Secure' if SECURE else '')
    def throttled(self):
        ip=self.client_address[0]; now=time.time()
        with db() as c:
            c.execute('BEGIN IMMEDIATE'); c.execute('DELETE FROM attempts WHERE created<?',(now-300,))
            if c.execute('SELECT count(*) FROM attempts WHERE ip=?',(ip,)).fetchone()[0]>=20: return True
            c.execute('INSERT INTO attempts VALUES(?,?)',(ip,now))
        return False
    def json(self,data,status=200): return self.respond(json.dumps(data),status,'application/json; charset=utf-8')
    def respond(self,body,status=200,typ='text/html; charset=utf-8',filename=None):
        data=body.encode() if isinstance(body,str) else body; self.send_response(status); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
        if filename: self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(filename,safe=''))
        self.send_header('Referrer-Policy','no-referrer')
        if hasattr(self,'sid'): self.send_header('Set-Cookie',self.cookie())
        self.end_headers(); self.wfile.write(data)
    def redirect(self,path='/',message=''):
        if message: path+='?'+urlencode({'msg':message})
        self.send_response(303); self.send_header('Location',path); self.send_header('Set-Cookie',self.cookie()); self.send_header('Content-Length','0'); self.send_header('Cache-Control','no-store'); self.end_headers()
    def fail(self,code=403): self.respond(page('Error',f'<h1>{code}</h1><p>Request not permitted or record not found.</p><a href="/">Return home</a>'),code)
    def do_GET(self):
        parsed=urlsplit(self.path); path=parsed.path; q=parse_qs(parsed.query); msg=q.get('msg',[''])[0][:500]
        if path in ('/style.css','/ui.js'): return self.respond((ROOT/'static'/path[1:]).read_bytes(),typ='text/css; charset=utf-8' if path.endswith('.css') else 'application/javascript; charset=utf-8')
        if path=='/health':
            with db() as c: c.execute('SELECT 1').fetchone()
            return self.json({'status':'ok','database':'reachable'})
        self.session(); token=self.s['csrf']; u=self.u
        if not u:
            if path=='/': return self.respond(landing(token,msg))
            if path=='/login': return self.respond(login_view(token,msg))
            if path=='/register': return self.respond(register_view(token,msg))
            if path.startswith('/api/'): return self.json({'error':'Authentication required'},401)
            return self.redirect('/login')
        if path in ('/','/login','/register'):
            try: pn=max(1,min(100000,int(q.get('page',['1'])[0])))
            except ValueError: pn=1
            return self.respond(dashboard(u,token,msg,q.get('q',[''])[0][:200],q.get('status',[''])[0],pn))
        if path=='/calendar':
            return self.respond(calendar_view(u,token,msg,q.get('month',[''])[0],q.get('date',[''])[0]))
        if path=='/settings':
            body='<div class="eyebrow">ACCOUNT / SETTINGS</div><h1>Your profile</h1><section class="panel"><p>Username: '+e(u['username'])+' · Role: '+e(u['role'])+'</p>'+form('/settings',token,field('Display name','name',u['name'],required=True),'Save profile')+'</section>'
            return self.respond(page('Settings',body,u,token,msg))
        if path=='/tracker':
            with db() as c:
                hs=c.execute("SELECT h.*, u.name AS recipient, o.name AS sender FROM handovers h LEFT JOIN users u ON h.successor=u.id JOIN users o ON h.owner=o.id WHERE (?='admin' OR h.owner=? OR h.successor=? OR h.coordinator=?) ORDER BY h.id DESC",(u['role'],u['id'],u['id'],u['id'])).fetchall()
                groups=[(h,c.execute('SELECT * FROM tasks WHERE handover_id=? ORDER BY id',(h['id'],)).fetchall()) for h in hs]
            return self.respond(tracker_view(u,token,msg,groups,q.get('state',[''])[0],q.get('q',[''])[0][:200]))
        if path=='/activity':
            with db() as c: rows=c.execute("SELECT a.*,h.title FROM audit a JOIN handovers h ON h.id=a.handover_id WHERE (?='admin' OR h.owner=? OR h.successor=? OR h.coordinator=?) ORDER BY a.id DESC LIMIT 100",(u['role'],u['id'],u['id'],u['id'])).fetchall()
            body='<div class="eyebrow">WORKSPACE / ACTIVITY</div><h1>Activity & notifications</h1><section class="panel">'+(''.join(f'<p class="audit"><a href="/handover/{r["handover_id"]}">{e(r["title"])}</a> · {e(r["actor"])} · {e(r["action"])}<small>{e(r["created"])} UTC</small></p>' for r in rows) or '<p>No activity recorded yet.</p>')+'</section>'
            return self.respond(page('Activity',body,u,token,msg))
        if path=='/api/handovers':
            with db() as c:
                rows=c.execute("SELECT * FROM handovers WHERE (?='admin' OR owner=? OR successor=? OR coordinator=?) ORDER BY id DESC LIMIT 100",(u['role'],u['id'],u['id'],u['id'])).fetchall()
                records=[{'id':h['id'],'title':h['title'],'organization':h['organization'],'status':h['status'],'readiness':readiness(h,c.execute('SELECT * FROM tasks WHERE handover_id=?',(h['id'],)).fetchall())[0]} for h in rows]
            return self.json({'handovers':records})
        exportmatch=re.fullmatch(r'/handover/(\d+)/export',path)
        if exportmatch:
            with db() as c:
                hid=int(exportmatch[1]); h=c.execute('SELECT * FROM handovers WHERE id=?',(hid,)).fetchone()
                if not h or not can_view(u,h): return self.fail()
                tasks=c.execute('SELECT * FROM tasks WHERE handover_id=? ORDER BY id',(hid,)).fetchall()
                docs=c.execute('SELECT filename,length(content) AS size FROM attachments WHERE handover_id=?',(hid,)).fetchall()
                logs=c.execute('SELECT actor,action,created FROM audit WHERE handover_id=? ORDER BY id',(hid,)).fetchall()
                score,gaps,_=readiness(h,tasks)
                payload={'handover':{k:h[k] for k in ('title','organization','status',*CONTEXT_FIELDS,*FIELDS)},'readiness':score,'missing':gaps,'tracking':summary(tasks),'activities':[dict(t) | {'tracking_state':task_state(t,tasks)} for t in tasks],'documents':[dict(f) for f in docs],'history':[dict(l) for l in logs]}
            return self.respond(json.dumps(payload,ensure_ascii=False,indent=2),typ='application/json; charset=utf-8',filename=f'handover-{hid}.json')
        filematch=re.fullmatch(r'/handover/(\d+)/file/(\d+)',path)
        if filematch:
            with db() as c:
                h=c.execute('SELECT * FROM handovers WHERE id=?',(int(filematch[1]),)).fetchone()
                if not h or not can_view(u,h): return self.fail()
                f=c.execute('SELECT * FROM attachments WHERE id=? AND handover_id=?',(int(filematch[2]),h['id'])).fetchone()
                if not f: return self.fail(404)
            return self.respond(bytes(f['content']),typ='application/octet-stream',filename=f['filename'])
        if path=='/new' and u['role'] in (*TEACHER_ROLES,'admin'):
            return self.respond(new_handover_view(u,token,msg))
        match=re.fullmatch(r'/handover/(\d+)',path)
        if match:
            with db() as c:
                hid=int(match[1]); h=c.execute('SELECT h.*,u.name AS recipient,u.username AS recipient_username,co.name AS reviewer,co.username AS reviewer_username FROM handovers h LEFT JOIN users u ON h.successor=u.id LEFT JOIN users co ON h.coordinator=co.id WHERE h.id=?',(hid,)).fetchone()
                if not h or not can_view(u,h): return self.fail()
                tasks=c.execute('SELECT * FROM tasks WHERE handover_id=? ORDER BY id',(hid,)).fetchall(); logs=c.execute('SELECT * FROM audit WHERE handover_id=? ORDER BY id DESC',(hid,)).fetchall(); files=c.execute('SELECT id,filename,length(content) AS size FROM attachments WHERE handover_id=?',(hid,)).fetchall()
            return self.respond(detail(u,h,tasks,logs,token,q.get('q',[''])[0][:200],msg,files))
        return self.fail(404)
    def do_POST(self):
        self.session(); path=urlsplit(self.path).path
        try: length=int(self.headers.get('Content-Length','0'))
        except ValueError: return self.fail(400)
        upload=re.fullmatch(r'/handover/(\d+)/upload',path)
        if upload:
            u=self.u; hid=int(upload[1]); target=f'/handover/{hid}'
            if not u or not 0<length<=4*1024*1024+65536: return self.fail(400)
            typ=self.headers.get('Content-Type','')
            if not typ.startswith('multipart/form-data') or '\n' in typ or '\r' in typ: return self.fail(400)
            msg=BytesParser(policy=default).parsebytes(('Content-Type: '+typ+'\r\nMIME-Version: 1.0\r\n\r\n').encode()+self.rfile.read(length))
            if not msg.is_multipart(): return self.fail(400)
            parts={x.get_param('name',header='content-disposition'):x for x in msg.iter_parts()}
            if 'csrf' not in parts or not hmac.compare_digest(parts['csrf'].get_payload(decode=True) or b'',self.s['csrf'].encode()): return self.fail()
            f=parts.get('file'); name=(f.get_filename() or '').replace('\\','/').split('/')[-1] if f else ''; content=f.get_payload(decode=True) if f else None
            if not name or len(name)>180 or any(ord(x)<32 for x in name) or Path(name).suffix.lower() not in {'.pdf','.txt','.csv','.png','.jpg','.jpeg','.docx','.xlsx','.pptx'} or not content or len(content)>4*1024*1024: return self.redirect(target,'Invalid file type or size.')
            with db() as c:
                c.execute('BEGIN IMMEDIATE'); h=c.execute('SELECT * FROM handovers WHERE id=?',(hid,)).fetchone()
                if not h or not can_edit(u,h): return self.fail()
                if c.execute('SELECT count(*) FROM attachments WHERE handover_id=?',(hid,)).fetchone()[0]>=20: return self.redirect(target,'Document limit reached.')
                c.execute('INSERT INTO attachments(handover_id,filename,content) VALUES(?,?,?)',(hid,name,content)); audit(c,hid,u,'Uploaded document: '+name)
            return self.redirect(target,'Document uploaded.')
        if not 0<length<=150000: return self.fail(400)
        try: data=parse_qs(self.rfile.read(length).decode(),keep_blank_values=True,max_num_fields=30)
        except (ValueError,UnicodeError): return self.fail(400)
        get=lambda k,n=12000: data.get(k,[''])[0].strip()[:n]
        if not hmac.compare_digest(get('csrf').encode(),self.s['csrf'].encode()): return self.fail()
        if path in ('/login','/register') and self.throttled(): return self.respond(page('Try again','<h1>Too many attempts</h1><p>Try again in five minutes.</p>'),429)
        if path=='/register':
            name=get('name',100); username=get('username',200).lower(); pw=data.get('password',[''])[0]; role=get('role',20)
            if self.u or not name or not re.fullmatch(r'[a-z0-9_]{3,50}',username) or len(pw)<6 or role not in (*TEACHER_ROLES,'coordinator'): return self.redirect('/register','Enter a name, valid username, password of at least 6 characters and role.')
            if role=='coordinator':
                invite=os.environ.get('SCHOOL_COORDINATOR_INVITE','')
                if not invite or not hmac.compare_digest(invite.encode(),get('invite',200).encode()): return self.redirect('/register','A valid school coordinator invitation is required.')
            try:
                with db() as c:
                    salt=secrets.token_hex(16); uid=c.execute('INSERT INTO users(username,name,role,salt,password) VALUES(?,?,?,?,?)',(username,name,role,salt,password_hash(pw,salt))).lastrowid
            except sqlite3.IntegrityError: return self.redirect('/register','Username unavailable.')
            self.rotate(uid); return self.redirect('/','Account created.')
        if path=='/login':
            with db() as c: u=c.execute('SELECT * FROM users WHERE username=?',(get('username',50).lower(),)).fetchone()
            if not u or not hmac.compare_digest(password_hash(data.get('password',[''])[0],u['salt']),u['password']): return self.redirect('/login','Invalid login.')
            self.rotate(u['id']); return self.redirect('/')
        u=self.u
        if not u: return self.fail()
        if path=='/logout':
            self.rotate(); return self.redirect('/')
        if path=='/settings':
            name=get('name',100)
            if not name: return self.redirect('/settings','Name is required.')
            with db() as c: c.execute('UPDATE users SET name=? WHERE id=?',(name,u['id']))
            return self.redirect('/settings','Profile saved.')
        if path=='/new' and u['role'] in (*TEACHER_ROLES,'admin'):
            values={k:get(k,200 if k in ('title','organization') else 100) for k in ('title','organization','successor','coordinator',*CONTEXT_FIELDS)}
            def retry(message):
                return self.respond(new_handover_view(u,self.s['csrf'],message,values))
            if not all(values[k] for k in ('title','organization',*CONTEXT_FIELDS)): return retry('Complete the title, school and class details.')
            from datetime import date
            try: date.fromisoformat(values['transfer_date'])
            except ValueError: return retry('Enter a valid handover date.')
            with db() as c:
                recipient_name=values['successor'].lower()
                coord_name=values['coordinator'].lower()
                r=c.execute("SELECT id FROM users WHERE username=? AND role IN ('teacher','outgoing','successor')",(recipient_name,)).fetchone() if recipient_name else None
                coord=c.execute("SELECT id FROM users WHERE username=? AND role='coordinator'",(coord_name,)).fetchone() if coord_name else None
                if recipient_name and (not r or r['id']==u['id']): return retry('Incoming teacher must be another registered teacher. Clear that username to save an unassigned draft.')
                if coord_name and not coord: return retry('Coordinator username not found. Clear it to save without a coordinator.')
                hid=c.execute('INSERT INTO handovers(title,organization,owner,successor,coordinator,grade,subject,term,transfer_date) VALUES(?,?,?,?,?,?,?,?,?)',(values['title'],values['organization'],u['id'],r['id'] if r else None,coord['id'] if coord else None,*[values[k] for k in CONTEXT_FIELDS])).lastrowid
                audit(c,hid,u,'Created teaching handover')
            return self.redirect(f'/handover/{hid}','Handover saved as draft.' if not r else 'Handover created.')
        m=re.fullmatch(r'/handover/(\d+)/(save|task|task_edit|toggle|submit|approve|return|context|no_tasks|finalize|assign|block|unblock)',path)
        if not m: return self.fail(404)
        hid=int(m[1]); op=m[2]; target=f'/handover/{hid}'
        with db() as c:
            c.execute('BEGIN IMMEDIATE'); h=c.execute('SELECT * FROM handovers WHERE id=?',(hid,)).fetchone()
            if not h or not can_view(u,h): return self.fail()
            if op in ('save','task','task_edit','submit','context','no_tasks','assign') and not can_edit(u,h): return self.fail()
            if op=='assign':
                recipient_name=get('successor',100).lower()
                coord_name=get('coordinator',100).lower()
                recipient=c.execute("SELECT id FROM users WHERE username=? AND role IN ('teacher','outgoing','successor')",(recipient_name,)).fetchone() if recipient_name else None
                coordinator=c.execute("SELECT id FROM users WHERE username=? AND role='coordinator'",(coord_name,)).fetchone() if coord_name else None
                if recipient_name and (not recipient or recipient['id']==u['id']): return self.redirect(target,'Enter another registered teacher username, or leave it blank.')
                if coord_name and not coordinator: return self.redirect(target,'Coordinator username not found.')
                c.execute('UPDATE handovers SET successor=?,coordinator=? WHERE id=?',(recipient['id'] if recipient else None,coordinator['id'] if coordinator else None,hid))
                audit(c,hid,u,'Updated staff assignments')
            elif op=='context':
                from datetime import date
                if not all(get(k,100) for k in CONTEXT_FIELDS): return self.redirect(target,'Complete the class details.')
                try: date.fromisoformat(get('transfer_date',100))
                except ValueError: return self.redirect(target,'Enter a valid date.')
                c.execute('UPDATE handovers SET grade=?,subject=?,term=?,transfer_date=? WHERE id=?',(*[get(k,100) for k in CONTEXT_FIELDS],hid)); audit(c,hid,u,'Updated class details')
            elif op=='no_tasks':
                if not h['no_open_tasks'] and c.execute('SELECT 1 FROM tasks WHERE handover_id=? AND done=0',(hid,)).fetchone(): return self.redirect(target,'Complete the open activities before declaring none pending.')
                c.execute('UPDATE handovers SET no_open_tasks=1-no_open_tasks WHERE id=?',(hid,)); audit(c,hid,u,'Updated pending-activity declaration')
            elif op=='save':
                c.execute('UPDATE handovers SET responsibilities=?,procedures=?,contacts=?,resources=?,lessons=? WHERE id=?',(*[get(k) for k in FIELDS],hid)); audit(c,hid,u,'Updated knowledge')
            elif op in ('task','task_edit'):
                title=get('title',200); due=get('due',20); p=get('priority',10); dep=get('dependency',200); category=get('category',50) or 'Other'; dep_raw=get('depends_on',20); task_raw=get('task',20)
                if not title or p not in ('Low','Medium','High') or category not in CATEGORIES: return self.redirect(target,'Invalid task details.')
                if due:
                    from datetime import date
                    try: date.fromisoformat(due)
                    except ValueError: return self.redirect(target,'Invalid date.')
                tasks=c.execute('SELECT * FROM tasks WHERE handover_id=?',(hid,)).fetchall()
                if dep_raw and not dep_raw.isdigit(): return self.redirect(target,'Invalid dependency.')
                dep_id=int(dep_raw) if dep_raw else None
                task_id=int(task_raw) if task_raw.isdigit() else None
                if not dependency_valid(tasks,task_id if op=='task_edit' else None,dep_id): return self.redirect(target,'Dependencies must be in the same handover and cannot form a cycle.')
                if op=='task_edit' and not any(t['id']==task_id for t in tasks): return self.fail(404)
                if op=='task_edit' and any(t['id']==task_id and t['done'] for t in tasks) and dep_id and not any(t['id']==dep_id and t['done'] for t in tasks): return self.redirect(target,'Reopen this activity before assigning an unfinished prerequisite.')
                if op=='task':
                    c.execute('INSERT INTO tasks(handover_id,title,due,priority,dependency,category,depends_on) VALUES(?,?,?,?,?,?,?)',(hid,title,due,p,dep,category,dep_id))
                    c.execute('UPDATE handovers SET no_open_tasks=0 WHERE id=?',(hid,))
                else:
                    if not c.execute('UPDATE tasks SET title=?,due=?,priority=?,dependency=?,category=?,depends_on=? WHERE id=? AND handover_id=?',(title,due,p,dep,category,dep_id,task_id,hid)).rowcount: return self.fail(404)
                audit(c,hid,u,('Added activity: ' if op=='task' else 'Updated activity: ')+title)
            elif op in ('block','unblock'):
                if u['role']!='admin': return self.fail()
                raw=get('task',20)
                if not raw.isdigit(): return self.fail(404)
                task=c.execute('SELECT * FROM tasks WHERE id=? AND handover_id=?',(int(raw),hid)).fetchone()
                if not task: return self.fail(404)
                if task['done']: return self.redirect(target,'Reopen the activity before blocking it.')
                reason=get('block_reason',300) if op=='block' else ''
                if op=='block' and not reason: return self.redirect(target,'Enter a blocker reason.')
                c.execute('UPDATE tasks SET block_reason=? WHERE id=? AND handover_id=?',(reason,task['id'],hid))
                audit(c,hid,u,('Blocked activity: '+reason+' — ' if reason else 'Cleared external blocker: ')+task['title'])
            elif op=='toggle':
                if u['role']!='admin': return self.fail()
                raw=get('task',20)
                if not raw.isdigit(): return self.fail(404)
                tid=int(raw)
                tasks=c.execute('SELECT * FROM tasks WHERE handover_id=?',(hid,)).fetchall()
                task=next((t for t in tasks if t['id']==tid),None)
                if not task: return self.fail(404)
                if not task['done'] and task_state(task,tasks)=='Blocked': return self.redirect(target,'Clear the external blocker first.' if task['block_reason'] else 'Finish the prerequisite activity first.')
                if task['done'] and any(t['depends_on']==tid and t['done'] for t in tasks): return self.redirect(target,'Reopen completed dependent activities first.')
                from datetime import datetime, timezone
                done=0 if task['done'] else 1
                c.execute('UPDATE tasks SET done=?,completed_at=? WHERE id=? AND handover_id=?',(done,datetime.now(timezone.utc).isoformat() if done else '',tid,hid))
                c.execute('UPDATE handovers SET no_open_tasks=0 WHERE id=? AND EXISTS (SELECT 1 FROM tasks WHERE handover_id=? AND done=0)',(hid,hid)); audit(c,hid,u,('Completed activity: ' if done else 'Reopened activity: ')+task['title'])
            elif op=='submit':
                if not h['successor'] and u['role']!='admin': return self.redirect(target,'Assign a registered incoming teacher before submitting.')
                tasks=c.execute('SELECT * FROM tasks WHERE handover_id=?',(hid,)).fetchall()
                if readiness(h,tasks)[0]!=100: return self.redirect(target,'Complete all readiness checks first.')
                c.execute("UPDATE handovers SET status='submitted' WHERE id=?",(hid,)); audit(c,hid,u,'Submitted for approval')
            elif op in ('approve','return','finalize'):
                if u['role']!='admin': return self.fail()
                if op=='return':
                    if h['status']=='draft': return self.redirect(target,'This handover is already a draft.')
                    reason=get('reason',500)
                    if not reason: return self.redirect(target,'Provide a revision reason.')
                    c.execute("UPDATE handovers SET status='draft' WHERE id=?",(hid,))
                    audit(c,hid,u,'Administrator reopened handover: '+reason)
                else:
                    if h['status'] not in ('draft','submitted','coordinator_review'): return self.redirect(target,'This handover is already approved.')
                    tasks=c.execute('SELECT * FROM tasks WHERE handover_id=?',(hid,)).fetchall()
                    score,gaps,_=readiness(h,tasks)
                    if score!=100 and get('acknowledge_missing',5)!='1':
                        return self.redirect(target,'Readiness is incomplete. Use Approve with missing information to confirm administrative approval.')
                    c.execute("UPDATE handovers SET status='approved' WHERE id=?",(hid,))
                    note='Administrator approved teaching handover'
                    if score!=100: note+=f' with incomplete readiness ({score}%): '+('; '.join(gaps))
                    if not h['successor']: note+=' (incoming teacher not assigned; administrative review only)'
                    audit(c,hid,u,note)
                    return self.redirect('/tracker' if get('return_to',20)=='tracker' else target,'Handover approved successfully.'+(' Readiness gaps remain recorded.' if score!=100 else ''))
        return self.redirect('/tracker' if get('return_to',20)=='tracker' else target,'Changes saved.')

if __name__=='__main__':
    init_db(); port=int(os.environ.get('HANDOVER_PORT','5000')); server=ThreadingHTTPServer((os.environ.get('HANDOVER_HOST','127.0.0.1'),port),Handler)
    print(f'Handover360 ready: http://127.0.0.1:{port}',flush=True); print('Demo accounts enabled.' if DEMO else 'Register your own account.',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
