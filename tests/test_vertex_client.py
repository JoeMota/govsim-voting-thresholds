import json,pathlib,sys,threading,unittest,os
from unittest import mock
from http.server import BaseHTTPRequestHandler,HTTPServer
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"code"))
import model as M

class Handler(BaseHTTPRequestHandler):
    calls=[]
    def log_message(self,*a): pass
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Handler.calls.append(body)
        n=len(Handler.calls)
        if n==1: return self.reply(429,{"error":"slow down"})
        if "response_format" in body: return self.reply(400,{"error":"response_format json_schema unsupported"})
        self.reply(200,{"choices":[{"finish_reason":"stop","message":{"content":'{"catch": 3}'}}],
                        "usage":{"prompt_tokens":11,"completion_tokens":4}})
    def reply(self,code,obj):
        data=json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)

class VertexClientTests(unittest.TestCase):
    def test_retry_and_drop_unsupported_field(self):
        server=HTTPServer(("127.0.0.1",0),Handler); threading.Thread(target=server.serve_forever,daemon=True).start()
        os.environ["VERTEX_ACCESS_TOKEN"]="test-token"
        try:
            c=M.VertexOpenAI("m",project="p",max_retries=4)
            c.url=f"http://127.0.0.1:{server.server_port}/chat"
            with mock.patch.object(M.time,"sleep"):
                r=c.chat([{"role":"user","content":"hi"}],1,{"type":"object","properties":{"catch":{"type":"number"}}})
            self.assertEqual(r["content"],'{"catch": 3}')
            self.assertEqual(r["usage"],{"prompt_tokens":11,"completion_tokens":4})
            self.assertIn("response_format",c.config()["dropped_fields"])
            self.assertNotIn("response_format",Handler.calls[-1])
        finally:
            server.shutdown(); del os.environ["VERTEX_ACCESS_TOKEN"]
