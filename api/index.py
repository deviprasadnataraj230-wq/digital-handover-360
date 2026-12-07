"""Vercel WSGI entry point. No ephemeral database fallback."""
import os
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

def app(environ, start_response):
    env = dict(environ)
    pairs = parse_qsl(env.get('QUERY_STRING',''), keep_blank_values=True)
    routes = [v for k,v in pairs if k == '__route']
    if routes:
        path = routes[-1]
        if not path.startswith('/') or path.startswith('//'):
            path = '/'
        env['PATH_INFO'] = path
        env['QUERY_STRING'] = urlencode([(k,v) for k,v in pairs if k != '__route'])
    path = env.get('PATH_INFO','/')
    if path=='/sit-campus.webp':
        payload=(ROOT/'static'/'sit-campus.webp').read_bytes()
        start_response('200 OK',[('Content-Type','image/webp'),('Cache-Control','public, max-age=3600'),('X-Content-Type-Options','nosniff')])
        return [payload]
    if not (os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL')):
        if path in ('/style.css','/ui.js'):
            name=path[1:]
            mime='text/css; charset=utf-8' if name.endswith('.css') else 'application/javascript; charset=utf-8'
            payload=(ROOT/'static'/name).read_bytes()
            start_response('200 OK',[('Content-Type',mime),('Cache-Control','no-store')])
            return [payload]
        if path=='/':
            from views import landing
            payload=landing('', 'Deployment connected. Configure DATABASE_URL in Vercel to enable accounts and persistent storage.').encode()
            start_response('200 OK',[('Content-Type','text/html; charset=utf-8'),('Cache-Control','no-store')])
            return [payload]
        payload=b'Database configuration required. Add DATABASE_URL in Vercel and redeploy.'
        start_response('503 Service Unavailable',[('Content-Type','text/plain; charset=utf-8'),('Cache-Control','no-store')])
        return [payload]
    from hosted import application
    return application(env,start_response)
