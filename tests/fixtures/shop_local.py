"""Local-only package source for the native download and resume flow."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import os
from pathlib import Path
import re
import time
import zipfile


class Package(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path != "/Aurora.zip" and not re.fullmatch(r"/Aurora\.zip\?item=[0-3]", self.path):
            self.send_error(404)
            return
        byte_range = re.fullmatch("bytes=([0-9]+)-([0-9]*)", self.headers.get("Range",""))
        start = int(byte_range[1]) if byte_range else 0
        end = min(int(byte_range[2]), len(blob)-1) if byte_range and byte_range[2] else len(blob)-1
        if start > end:
            self.send_error(416)
            return
        if start:
            Path("served-range").touch()
        self.send_response(206 if byte_range else 200)
        if byte_range:
            self.send_header("Content-Range",f"bytes {start}-{end}/{len(blob)}")
        self.send_header("Accept-Ranges","bytes")
        self.send_header("Content-Length",end-start+1)
        self.end_headers()
        for i in range(start,end+1,65536):
            try:
                self.wfile.write(blob[i:min(i+65536,end+1)])
            except (ConnectionResetError,BrokenPipeError):
                break
            time.sleep(.12 if "?" in self.path else .05)


if __name__=="__main__":
    if (os.getenv("QUICKINTOSH_ISOLATED")!="1" or os.getenv("WLR_BACKENDS")!="headless"
        or Path.home()!=Path.cwd() or not Path.home().name.startswith("qi-review-gaming-")):
        raise SystemExit(1)
    buffer=BytesIO()
    with zipfile.ZipFile(buffer,"w",compression=zipfile.ZIP_STORED) as z:
        z.writestr("Aurora/demo.exe",b"Not executable")
        z.writestr("Aurora/data",bytes(7*1024**2))
    blob=buffer.getvalue()
    with ThreadingHTTPServer(("127.0.0.1",0),Package) as server:
        Path("shop-url").write_text(f"http://127.0.0.1:{server.server_port}/Aurora.zip")
        server.serve_forever()
