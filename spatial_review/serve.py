"""Loopback-only report server with a narrow file allowlist."""
import argparse
import http.server
from pathlib import Path
import urllib.parse
from .sources import ROOT
from .build import verify

class Handler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path == '/':
            self.send_response(302); self.send_header('Location','/web/'); self.end_headers(); return
        relative = Path(path.lstrip('/'))
        target = (ROOT / relative).resolve()
        allowed_web = target.is_relative_to((ROOT/'web').resolve())
        allowed_report = target.parent == (ROOT/'reports').resolve() and target.name in {'analysis.json','map-data.json','park-metrics.csv','spatial-review.gpkg','map-review.pdf','build-manifest.json'}
        if not (allowed_web or allowed_report) or '..' in relative.parts:
            self.send_error(404); return
        if target.is_dir() and path != '/web/':
            self.send_error(404); return
        return super().send_head()
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT),**kwargs)

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8797);args=parser.parse_args()
    verify(ROOT/'reports')
    server=http.server.ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    print(f'Local: http://127.0.0.1:{args.port}/web/',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
