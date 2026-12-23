"""Hand local files to a web page in the browser pane, and take canvas captures back.

    python serve_uploads.py DIR [PORT=8765] [CAPTURE_DIR=DIR]

GET  http://127.0.0.1:PORT/<file>  serves DIR with CORS and private-network headers, so a page script can fetch a file and put it in
     the page's <input type=file> (DataTransfer) - how the four views reach tripo3d.ai. Sites with a strict CSP (mixamo.com) block it:
     the owner drags the file in there.
POST http://127.0.0.1:PORT/<name>  body = a canvas data URL -> CAPTURE_DIR/<name>.png (a 3D viewer's frame at full size).
Bound to 127.0.0.1 only; stop it when the upload is done.
"""
import base64, functools, http.server, os, re, sys


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204); self.end_headers()

    def do_POST(self):
        name = re.sub(r'[^\w-]', '', self.path.strip('/').split('?')[0]) or 'capture'
        data = self.rfile.read(int(self.headers['Content-Length'])).split(b',', 1)[-1]
        with open(os.path.join(CAPTURE, name + '.png'), 'wb') as f: f.write(base64.b64decode(data))
        self.send_response(200); self.end_headers()


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    root = os.path.abspath(sys.argv[1]); port = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
    CAPTURE = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else root
    print(f'serving {root} on http://127.0.0.1:{port}/ (captures -> {CAPTURE})', flush=True)
    http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Handler, directory=root)).serve_forever()
