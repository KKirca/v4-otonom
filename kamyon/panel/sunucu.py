"""Panel sunucusu. YALNIZ 127.0.0.1; internet gerekmez, disari hicbir sey gondermez.

  ./py -m panel.sunucu [--port 8765] [--acma]       bash goster.sh panel
"""
import argparse
import http.server
import json
import os
import re
import sys
import urllib.parse
import webbrowser

BURA = os.path.dirname(os.path.abspath(__file__))
KAYIT, VIDEO, CANLI = os.path.join(BURA, "kayitlar"), os.path.join(os.path.dirname(BURA), "videolar"), os.path.join(os.path.dirname(BURA), "logs", "canli.json")


class Istek(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _yolla(self, veri, tur, kod=200, ek=()):
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(veri)))
        self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline'")
        for a, b in ek:
            self.send_header(a, b)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(veri)

    def do_GET(self):
        yol = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        try:
            if yol in ("/", "/index.html"):
                return self._yolla(open(os.path.join(BURA, "index.html"), "rb").read(), "text/html; charset=utf-8")
            if yol == "/liste":
                L = []
                for f in sorted(os.listdir(KAYIT)):
                    if f.endswith(".json"):
                        m = re.match(rb'\{"baslik":("(?:[^"\\]|\\.)*")', open(os.path.join(KAYIT, f), "rb").read(600))
                        L.append([f[:-5], json.loads(m.group(1)) if m else f[:-5]])
                if os.path.exists(CANLI):
                    L.append(["canli", "Canlı yolculuk"])
                return self._yolla(json.dumps(L).encode(), "application/json")
            if yol == "/canli.json" and os.path.exists(CANLI):
                return self._yolla(open(CANLI, "rb").read(), "application/json")
            m = re.fullmatch(r"/kayit/([\w\-]+)", yol)
            if m and os.path.exists(os.path.join(KAYIT, m.group(1) + ".json")):
                return self._yolla(open(os.path.join(KAYIT, m.group(1) + ".json"), "rb").read(), "application/json")
            m = re.fullmatch(r"/video/([\w\-]+\.mp4)", yol)
            if m and os.path.exists(os.path.join(VIDEO, m.group(1))):
                v = open(os.path.join(VIDEO, m.group(1)), "rb").read()
                r = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
                if r:
                    a, b = int(r.group(1)), int(r.group(2) or len(v) - 1)
                    b = min(b, len(v) - 1)
                    return self._yolla(v[a:b + 1], "video/mp4", 206, [("Content-Range", "bytes %d-%d/%d" % (a, b, len(v))), ("Accept-Ranges", "bytes")])
                return self._yolla(v, "video/mp4", 200, [("Accept-Ranges", "bytes")])
            self._yolla(b"yok", "text/plain", 404)
        except (BrokenPipeError, ConnectionResetError):
            pass

    do_HEAD = do_GET


def sunucu(port=8765):
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), Istek)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--acma", action="store_true", help="tarayiciyi acma")
    a = ap.parse_args()
    s = sunucu(a.port)
    print("Panel: http://127.0.0.1:%d  (kapatmak icin Ctrl+C)" % a.port, flush=True)
    if not a.acma:
        webbrowser.open("http://127.0.0.1:%d" % a.port)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
