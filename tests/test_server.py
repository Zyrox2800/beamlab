import json, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from beamlab.server import Handler

class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start();cls.url=f'http://127.0.0.1:{cls.server.server_port}'
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def post(self,path,data):
        return urllib.request.urlopen(urllib.request.Request(self.url+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'}),timeout=5)
    def test_static(self):
        with urllib.request.urlopen(self.url) as r:self.assertIn(b'BeamLab',r.read())
    def test_solve(self):
        with self.post('/api/solve',{'elements':4}) as r:self.assertIn('samples',json.load(r))
    def test_convergence(self):
        with self.post('/api/convergence',{'point':0,'uniform':1000}) as r:self.assertEqual(len(json.load(r)),7)
    def test_invalid(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:self.post('/api/solve',{'elements':1000})
        self.assertEqual(ctx.exception.code,400)
    def test_path_traversal(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:urllib.request.urlopen(self.url+'/../solver.py')
        self.assertEqual(ctx.exception.code,404)
