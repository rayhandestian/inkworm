import http.server,sys
class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(s):
        if 'csp' in s.path: s.send_header('Content-Security-Policy',"default-src 'none'; script-src 'nonce-abc'; style-src 'self'; img-src 'self' data:; require-trusted-types-for 'script'")
        s.send_header('Access-Control-Allow-Origin','*') if 'open' in s.path else None
        super().end_headers()
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1])),H).serve_forever()
