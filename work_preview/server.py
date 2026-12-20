import os
import re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = {
    "/": (os.path.join(ROOT, "work_preview", "index.html"), "text/html; charset=utf-8"),
    "/index.html": (os.path.join(ROOT, "work_preview", "index.html"), "text/html; charset=utf-8"),
    "/video.mp4": (os.path.join(ROOT, "output", "SaGaTaungSa_2DFilm_Flipbook_Demo.mp4"), "video/mp4"),
    "/full.mp4": (os.path.join(ROOT, "output", "SaGaTaungSa_Inwa_Comedy_16x9_AI_Geek.mp4"), "video/mp4"),
    "/qa.jpg": (os.path.join(ROOT, "skt_seq", "QA_demo_sheet.jpg"), "image/jpeg"),
}

class RangeHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[preview] {self.address_string()} - {fmt % args}", flush=True)

    def _serve(self, send_body=True):
        path = self.path.split("?", 1)[0]
        if path not in FILES:
            self.send_error(404, "Not found")
            return
        fp, ctype = FILES[path]
        if not os.path.isfile(fp):
            self.send_error(404, "File missing")
            return

        size = os.path.getsize(fp)
        rng_hdr = self.headers.get("Range")
        if rng_hdr:
            m = re.match(r"bytes=(\d*)-(\d*)", rng_hdr)
            if m:
                start_s, end_s = m.groups()
                start = int(start_s) if start_s else 0
                end = int(end_s) if end_s else size - 1
                end = min(end, size - 1)
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                length = end - start + 1
                self.send_response(206)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Content-Length", str(length))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                if send_body:
                    with open(fp, "rb") as f:
                        f.seek(start)
                        rem = length
                        while rem > 0:
                            chunk = f.read(min(65536, rem))
                            if not chunk:
                                break
                            try:
                                self.wfile.write(chunk)
                            except BrokenPipeError:
                                break
                            rem -= len(chunk)
                return

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if send_body:
            with open(fp, "rb") as f:
                while True:
                    chunk = f.read(65536)
                    if not chunk:
                        break
                    try:
                        self.wfile.write(chunk)
                    except BrokenPipeError:
                        break

    def do_GET(self):
        self._serve(True)

    def do_HEAD(self):
        self._serve(False)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), RangeHandler)
    print(f"Video preview server listening on http://0.0.0.0:{port}", flush=True)
    server.serve_forever()
