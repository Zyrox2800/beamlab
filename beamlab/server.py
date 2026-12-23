"""Loopback-only HTTP API and browser interface."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .solver import Beam, solve

ROOT = Path(__file__).parent/'static'
FILES = {'/': ('index.html','text/html'), '/app.js': ('app.js','text/javascript'), '/style.css': ('style.css','text/css')}

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, mime='application/json'):
        body = data if isinstance(data,bytes) else json.dumps(data,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'")
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path not in FILES: return self.reply(404,{'error':'Not found'})
        name,mime=FILES[self.path]; self.reply(200,(ROOT/name).read_bytes(),mime)

    def do_POST(self):
        if self.path not in ('/api/solve','/api/convergence'): return self.reply(404,{'error':'Not found'})
        try:
            if self.headers.get_content_type()!='application/json': raise ValueError('Expected JSON')
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=8192: raise ValueError('Invalid request size')
            obj=json.loads(self.rfile.read(size))
            if not isinstance(obj,dict): raise ValueError('Expected an object')
            b=Beam(**obj); b.validate()
            if self.path=='/api/solve': result=solve(b)
            else:
                from dataclasses import replace
                result=[]
                for n in (1,2,4,8,16,32,64):
                    s=solve(replace(b,elements=n))
                    result.append({'elements':n,'max_error':s['max_error'],'relative_error':s['relative_error']})
            self.reply(200,result)
        except (TypeError,ValueError,ArithmeticError) as exc: self.reply(400,{'error':str(exc)})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8000)
    args=parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'BeamLab: http://127.0.0.1:{server.server_port}',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
