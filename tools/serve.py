"""SALVEMINI / LAB — server HTTP locale, non destinato alla produzione."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from functools import partial
import argparse

DOCS=Path(__file__).resolve().parents[1]/'docs'

class Handler(SimpleHTTPRequestHandler):
    def send_error(self,code,message=None,explain=None):
        if code!=404:
            return super().send_error(code,message,explain)
        body=(DOCS/'404.html').read_bytes()
        self.send_response(404)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if self.command!='HEAD': self.wfile.write(body)

    def list_directory(self,path):
        self.send_error(404)
        return None

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8000)
    args=parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',args.port),partial(Handler,directory=str(DOCS))) as server:
        print(f'Anteprima locale: http://127.0.0.1:{server.server_port}/',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
