"""Read-only Debian archive relay for a restricted QEMU user network."""
import http.server
import re
import shutil
import sys
import urllib.error
import urllib.request


def upstream(path):
    if not re.fullmatch(r'/(debian|debian-security)/(dists|pool)/[a-zA-Z0-9_./+~%-]+', path):
        raise ValueError(path)
    if '..' in path or '%' in re.sub(r'%(?:2[bB]|7[eE])', '', path):
        raise ValueError(path)
    return 'https://deb.debian.org' + path


class RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Archive(http.server.BaseHTTPRequestHandler):
    # QEMU starts a fresh process for each connection on the guest-only port.
    def setup(self):
        self.rfile = sys.stdin.buffer
        self.wfile = sys.stdout.buffer

    def finish(self):
        self.wfile.flush()

    def log_message(self, *_):
        pass

    def do_GET(self):
        try:
            url = upstream(self.path)
        except ValueError:
            self.send_error(404)
            return
        try:
            stream = urllib.request.build_opener(RejectRedirect()).open(url, timeout=180)
        except urllib.error.HTTPError as e:
            self.send_error(e.code)
            return
        except (urllib.error.URLError, OSError):
            self.send_error(502)
            return
        with stream:
            self.send_response(200)
            for key in ('Content-Length', 'Last-Modified', 'Content-Type'):
                if key in stream.headers:
                    self.send_header(key, stream.headers[key])
            self.end_headers()
            shutil.copyfileobj(stream, self.wfile, 131072)


if __name__ == '__main__':
    Archive(None, ('guest', 0), None)
