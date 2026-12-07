"""Wayback simulado para o ensaio do roteiro: toda URL tem uma captura 1 dia depois da data do endereco (?d=)."""
import http.server, socketserver, sys, json, urllib.parse, re
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path == "/robots.txt":
            self.send_response(200); self.end_headers(); self.wfile.write(b"User-agent: *\nDisallow: /save/\n"); return
        if u.path == "/cdx/search/cdx":
            q = dict(urllib.parse.parse_qsl(u.query))
            m = re.search(r"-(\d{8})/?$", q["url"])
            rows = [["timestamp", "original", "statuscode"]] + ([[m.group(1) + "120000", q["url"], "200"]] if m else [])
            self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(rows if m else []).encode()); return
        self.send_response(200); self.end_headers(); self.wfile.write(b"<html><h1>pagina</h1></html>")
srv = socketserver.ThreadingTCPServer(("127.0.0.1", int(sys.argv[1])), H)
srv.serve_forever()
