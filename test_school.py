"""Integration tests using fictional staff and classes only."""
import os, tempfile, re, uuid, unittest, json
from wsgiref.util import setup_testing_defaults
from io import BytesIO
from urllib.parse import urlencode

temp = tempfile.TemporaryDirectory()
os.environ.setdefault('HANDOVER_DB',temp.name+'/test.db')
os.environ['HANDOVER_DEMO']='0'
os.environ['SCHOOL_COORDINATOR_INVITE']='test-invite-not-for-production'
os.environ['HANDOVER_ADMIN_USERNAME']='ci_superadmin'
os.environ['HANDOVER_ADMIN_PASSWORD']='FictionalAdminPassword123!'
from hosted import application

class Client:
    def __init__(self): self.cookie=''
    def req(self,path,values=None,raw=None,content_type='application/x-www-form-urlencoded',binary=False):
        env={};setup_testing_defaults(env)
        route,_,query=path.partition('?')
        env['PATH_INFO']=route;env['QUERY_STRING']=query
        env['HTTP_COOKIE']=self.cookie
        env['REMOTE_ADDR']='127.0.0.1'
        env['REQUEST_METHOD']='POST' if values is not None or raw is not None else 'GET'
        data=raw if raw is not None else urlencode(values).encode() if values is not None else b''
        env['CONTENT_LENGTH']=str(len(data));env['CONTENT_TYPE']=content_type;env['wsgi.input']=BytesIO(data)
        response={}
        def start(status,headers):
            response['status']=int(status.split()[0]);response['headers']=dict(headers)
        body=b''.join(application(env,start))
        if not binary: body=body.decode()
        if 'Set-Cookie' in response['headers']: self.cookie=response['headers']['Set-Cookie'].split(';')[0]
        return response['status'],response['headers'],body
    def post(self,path,values,source=None):
        _,_,body=self.req(source or path)
        token=re.search(r'name="csrf" value="([^"]+)"',body).group(1)
        return self.req(path,dict(values,csrf=token))

class Workflow(unittest.TestCase):
    def test_password_lengths(self):
        suffix=uuid.uuid4().hex[:10]
        for i,password in enumerate(('Six123','LongPassword!'*25)):
            client=Client()
            username='pw'+str(i)+suffix
            status,_,_=client.post('/register',dict(name='Fictional teacher',username=username,password=password,role='teacher'))
            self.assertEqual(status,303)
            self.assertIn('Teaching handovers',client.req('/')[2])
            client.post('/logout',{},'/')
            client.post('/login',dict(username=username,password=password))
            self.assertIn('Teaching handovers',client.req('/')[2])
        visitor=Client()
        self.assertIn('action="/login"',visitor.req('/')[2])
        self.assertNotIn('class="entry-art product-art"',visitor.req('/login')[2])
        self.assertIn('data-theme-toggle',visitor.req('/login')[2])
        self.assertNotIn('Illustrative workspace',visitor.req('/register')[2])
        self.assertIn('data-theme-toggle',visitor.req('/register')[2])
        self.assertIn('handover360-theme',visitor.req('/ui.js')[2])
        self.assertIn('data-theme="light"',visitor.req('/style.css')[2])
        self.assertNotIn('No loose ends',visitor.req('/')[2])
        self.assertEqual(visitor.req('/login',dict(username='nonexistent',password='wrong'))[0],403)
        client=Client()
        status,headers,_=client.post('/register',dict(name='Fictional teacher',username='short'+suffix,password='short',role='teacher'))
        self.assertEqual(status,303)
        self.assertTrue(headers['Location'].startswith('/register?'))
    def test_staff_handover(self):
        suffix=uuid.uuid4().hex[:10]
        a,b,c,d,admin=Client(),Client(),Client(),Client(),Client()
        admin.post('/login',dict(username='ci_superadmin',password='FictionalAdminPassword123!'))
        self.assertIn('Super administrator',admin.req('/')[2])
        self.assertIn('New handover',admin.req('/')[2])
        for client,role,prefix in [(a,'teacher','out'),(b,'teacher','in'),(c,'coordinator','coord'),(d,'teacher','other')]:
            status,_,_=client.post('/register',dict(name='Fictional staff',username=prefix+suffix,password='FictionalPassword123!',role=role,invite='test-invite-not-for-production'))
            self.assertEqual(status,303)
            self.assertIn('Teaching handovers',client.req('/')[2])
        status,headers,_=a.post('/new',dict(title='Unassigned draft',organization='Example school',successor='',coordinator='',grade='8A',subject='Maths',term='Term 2',transfer_date='2027-01-05'))
        self.assertEqual(status,303)
        draft=headers['Location'].split('?')[0]
        self.assertIn('Unassigned draft',a.req(draft)[2])
        self.assertIn('Not assigned',a.req(draft)[2])
        self.assertEqual(d.req(draft)[0],403)
        _,headers,_=a.post(draft+'/submit',{},draft)
        self.assertIn('Assign a registered incoming teacher',a.req(headers['Location'])[2])
        self.assertIn('Unassigned draft',a.req('/')[2])
        self.assertEqual(a.req('/tracker')[0],200)
        self.assertEqual(a.req('/calendar')[0],200)
        a.post(draft+'/assign',dict(successor='in'+suffix,coordinator=''),draft)
        self.assertEqual(b.req(draft)[0],200)
        self.assertIn('Approve with missing information',admin.req(draft)[2])
        self.assertIn('Approve with missing information',admin.req('/tracker')[2])
        _,headers,_=admin.post(draft+'/approve',{},draft)
        self.assertIn('Readiness is incomplete',admin.req(headers['Location'])[2])
        self.assertEqual(b.post(draft+'/approve',dict(acknowledge_missing='1'),draft)[0],403)
        _,headers,_=admin.post(draft+'/approve',dict(acknowledge_missing='1',return_to='tracker'),draft)
        self.assertTrue(headers['Location'].startswith('/tracker?'))
        self.assertIn('Handover approved successfully',admin.req(headers['Location'])[2])
        incomplete=json.loads(admin.req(draft+'/export')[2])
        self.assertEqual(incomplete['handover']['status'],'approved')
        self.assertLess(incomplete['readiness'],100)
        self.assertTrue(incomplete['missing'])
        self.assertTrue(any('incomplete readiness' in entry['action'] for entry in incomplete['history']))
        admin.post(draft+'/return',dict(reason='Continue entering missing information'),draft)
        self.assertEqual(json.loads(admin.req(draft+'/export')[2])['handover']['status'],'draft')
        status,_,body=a.post('/new',dict(title='Keep this title',organization='Example school',successor='unknown'+suffix,grade='8A',subject='Maths',term='Term 2',transfer_date='2027-01-05'))
        self.assertEqual(status,200)
        self.assertIn('Keep this title',body)
        self.assertIn('unassigned draft',body)
        status,headers,_=a.post('/new',dict(title='Grade 8 Maths',organization='Example school',successor='in'+suffix,coordinator='coord'+suffix,grade='8A',subject='Maths',term='Term 2',transfer_date='2027-01-05'))
        self.assertEqual(status,303)
        path=headers['Location'].split('?')[0]
        self.assertRegex(path,r'^/handover/\d+$')
        self.assertEqual(d.req(path)[0],403)
        self.assertIn('Class details',a.req(path)[2])
        status,headers,_=a.post(path+'/submit',{},path)
        self.assertEqual(status,303)
        self.assertIn('Complete all readiness checks',a.req(headers['Location'])[2])
        self.assertNotIn('Accept teaching handover',b.req(path)[2])
        status,_,_=a.post(path+'/save',dict(responsibilities='Daily teaching',procedures='Fractions complete; algebra next',contacts='School office',resources='Textbook chapter 3',lessons='Use worked examples'),path)
        self.assertEqual(status,303)
        status,_,_=a.post(path+'/task',dict(title='Prepare assessment',due='2027-01-06',priority='High',dependency='Coordinator review',category='Assessment'),path)
        self.assertEqual(status,303)
        self.assertIn('100%',a.req(path)[2])
        self.assertIn('Schedule',a.req('/')[2])
        cal=a.req('/calendar?month=2027-01&date=2027-01-06')[2]
        self.assertIn('January 2027',cal)
        self.assertIn('Prepare assessment',cal)
        self.assertIn('Grade 8 Maths',cal)
        self.assertNotIn('Prepare assessment',d.req('/calendar?month=2027-01')[2])
        self.assertEqual(Client().req('/calendar')[0],303)
        self.assertIn('Calendar',a.req('/calendar?month=invalid')[2])
        token=re.search(r'name="csrf" value="([^"]+)"',a.req(path)[2]).group(1)
        boundary='fictional-file-test'
        content=b'Fictional lesson plan: practice linear equations.'
        raw=(f'--{boundary}\r\nContent-Disposition: form-data; name="csrf"\r\n\r\n{token}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="lesson.txt"\r\nContent-Type: text/plain\r\n\r\n').encode()+content+f'\r\n--{boundary}--\r\n'.encode()
        self.assertEqual(a.req(path+'/upload',raw=raw,content_type='multipart/form-data; boundary='+boundary)[0],303)
        view=a.req(path)[2]
        link=re.search(r'href="(/handover/\d+/file/\d+)">lesson.txt',view).group(1)
        self.assertEqual(b.req(link,binary=True)[2],content)
        self.assertEqual(d.req(link)[0],403)
        report=json.loads(a.req(path+'/export')[2])
        self.assertEqual(report['documents'][0]['filename'],'lesson.txt')
        first=report['activities'][0]['id']
        a.post(path+'/task',dict(title='Publish assessment',due='2027-01-07',priority='High',dependency='',category='Assessment',depends_on=str(first)),path)
        report=json.loads(a.req(path+'/export')[2])
        second=next(t['id'] for t in report['activities'] if t['title']=='Publish assessment')
        self.assertEqual(report['tracking']['blocked'],1)
        admin.post(path+'/block',dict(task=str(first),block_reason='Awaiting printed materials'),path)
        self.assertEqual(json.loads(a.req(path+'/export')[2])['tracking']['blocked'],2)
        self.assertIn('Awaiting printed materials',a.req('/tracker?state=Blocked')[2])
        self.assertIn('Clear blocker',admin.req('/tracker?state=Blocked')[2])
        _,headers,_=admin.post(path+'/toggle',dict(task=str(first)),path)
        self.assertIn('Clear the external blocker',a.req(headers['Location'])[2])
        self.assertEqual(d.post(path+'/block',dict(task=str(first),block_reason='Unauthorized'),'/')[0],403)
        admin.post(path+'/unblock',dict(task=str(first)),path)
        self.assertEqual(json.loads(a.req(path+'/export')[2])['tracking']['blocked'],1)
        self.assertIn('Publish assessment',a.req('/tracker?state=Blocked')[2])
        self.assertEqual(d.req(path+'/export')[0],403)
        _,headers,_=a.post(path+'/task_edit',dict(task=str(first),title='Prepare assessment',due='2027-01-06',priority='High',dependency='Coordinator review',category='Assessment',depends_on=str(second)),path)
        self.assertIn('cycle',a.req(headers['Location'])[2])
        _,headers,_=admin.post(path+'/toggle',dict(task=str(second)),path)
        self.assertIn('prerequisite',a.req(headers['Location'])[2])
        admin.post(path+'/toggle',dict(task=str(first)),path)
        self.assertEqual(json.loads(a.req(path+'/export')[2])['tracking']['blocked'],0)
        self.assertIn('100%',a.req(path)[2])
        a.post(path+'/submit',{},path)
        self.assertNotIn('Approve handover',b.req(path)[2])
        self.assertEqual(b.post(path+'/approve',{},path)[0],403)
        self.assertEqual(c.post(path+'/finalize',{},path)[0],403)
        self.assertEqual(a.post(path+'/toggle',dict(task=str(second)),path)[0],403)
        self.assertIn('Approve handover',admin.req('/tracker')[2])
        self.assertIn('Handover approvals',a.req('/tracker')[2])
        admin.post(path+'/approve',{},path)
        self.assertIn('approved',a.req(path)[2])
        admin.post(path+'/toggle',dict(task=str(second)),path)
        report=json.loads(b.req(path+'/export')[2])
        self.assertEqual(report['tracking']['completed'],2)
        self.assertEqual(admin.req(path)[0],200)
        analytics=b.req('/')[2]
        self.assertIn('Handover analytics',analytics)
        self.assertIn('data-theme-toggle',analytics)
        self.assertIn('Activity completion: 100%',analytics)
        self.assertIn('2 of 2 activities complete',analytics)
        self.assertTrue(all(t['completed_at'] for t in report['activities']))
        a.post('/logout',{},'/')
        self.assertEqual(a.req(path)[0],303)
        a.post('/login',dict(username='out'+suffix,password='FictionalPassword123!'))
        self.assertIn('Fractions complete',a.req(path)[2])
        self.assertEqual(a.req('/health')[0],200)

if __name__=='__main__': unittest.main()
