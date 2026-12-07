"""WSGI transport for the existing Handover360 request handlers."""
import io
import os
from http import HTTPStatus
from urllib.parse import quote
from app import Handler
from database import DB, init_db, DEMO, SECURE

if os.environ.get('RENDER') == 'true' and (DEMO or not SECURE):
    raise RuntimeError('Render requires demo disabled and secure cookies enabled.')
DB.parent.mkdir(parents=True, exist_ok=True)
init_db()

class Request(Handler):
    def __init__(self, environ):
        self.headers = {k[5:].replace('_','-').title(): v for k,v in environ.items() if k.startswith('HTTP_')}
        self.headers['Content-Type'] = environ.get('CONTENT_TYPE','')
        self.headers['Content-Length'] = environ.get('CONTENT_LENGTH','') or '0'
        self.path = quote(environ.get('PATH_INFO','/'), safe='/')
        if environ.get('QUERY_STRING'): self.path += '?' + environ['QUERY_STRING']
        self.client_address = (environ.get('REMOTE_ADDR','unknown'),0)
        self.rfile = environ['wsgi.input']
        self.wfile = io.BytesIO()
        self.response_headers = []
        self.status = 500
    def send_response(self, code, message=None): self.status = code
    def send_header(self, name, value): self.response_headers.append((name,str(value)))
    def end_headers(self): pass

def application(environ, start_response):
    request = Request(environ)
    method = environ.get('REQUEST_METHOD')
    if method == 'GET': request.do_GET()
    elif method == 'POST': request.do_POST()
    elif method == 'HEAD': request.do_GET()
    else: request.respond('Method not allowed',405,'text/plain; charset=utf-8')
    headers=request.response_headers
    if SECURE: headers.append(('Strict-Transport-Security','max-age=31536000'))
    start_response(f'{request.status} {HTTPStatus(request.status).phrase}',headers)
    return [b'' if method == 'HEAD' else request.wfile.getvalue()]
