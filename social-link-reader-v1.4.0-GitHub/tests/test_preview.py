import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch, Mock

path=Path(__file__).resolve().parents[1]/'skills/social-link-reader/scripts/preview.py'
spec=importlib.util.spec_from_file_location("preview",path)
p=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
ig="https://www.instagram.com/reel/Sample_Reel/"
th="https://www.threads.com/@example_creator/post/Sample_Post"

def html(url,text="A &amp; B"):
    return (f'<meta content="{url}" property="og:url" />'
            f'<meta property="og:description" content="{text}" />'
            '<meta property="og:image" content="https://example.org/hidden" />')

class TestReader(unittest.TestCase):
    def test_allowed(self):
        for url in [ig,th,th.replace(".com",".net"),ig.replace("/reel/","/p/"),
                    ig.replace("/reel/","/example_creator/reel/"),"https://www.instagram.com/share/reel/abcxyz/"]:
            self.assertEqual(p.normalize(url+'?igsh=PRIVATE#frag')[1],url)
        self.assertEqual(p.normalize(th.replace('@','%40'))[1],th)
    def test_blocked_inputs(self):
        read=Mock()
        for url in ["file:///C:/example","http://instagram.com/p/abcd","https://127.0.0.1/p/1234",
                    "https://instagram.com.example.org/reel/abcde","https://instagram.com@evil.com/p/abcde",
                    "https://user:pass@www.instagram.com/p/abcde","https://instagram.com:8443/p/abcde",
                    "https://www.threads.com/login","https://www.instagram.com/accounts/login/",
                    "https://instagram.com/p/..%2fsecret","https://www.threads.com/@example_creator/post/xxxx/../",
                    "https://www.instagram.com/direct/inbox/",ig+"\n",ig+"\\",ig+"?"+("x"*2100)]:
            with self.assertRaises(p.Unavailable): p.preview(url, read)
        read.assert_not_called()
    def test_one_site_redirect(self):
        calls=[]
        def read(url):
            calls.append(url)
            return (th,None) if len(calls)==1 else (None,html(th))
        self.assertEqual(p.preview(th.replace('.com','.net'),read)['canonical'],th)
        self.assertEqual(len(calls),2)
    def test_cross_site_and_loop(self):
        for target in [th,ig,'https://example.org/p/abcd','https://instagram.com/p/different']:
            read=Mock(return_value=(target,None))
            with self.assertRaises(p.Unavailable): p.preview(ig,read)
            self.assertEqual(read.call_count,1)
    def test_misleading_page(self):
        for page in ['<title>Login</title>',html(th),html(ig,""),html(ig.replace("Sample_Reel","xxxx"))]:
            with self.assertRaises(p.Unavailable): p.preview(ig,lambda _: (None,page))
    def test_metadata_only(self):
        out=p.preview(ig,lambda _: (None,html(ig)))
        self.assertEqual(out['untrusted_post_data']['description'],'A & B')
        self.assertFalse(any(out[k] for k in ("audio_observed","video_observed","images_observed")))
        self.assertNotIn('example.org',str(out))
        self.assertEqual(out['evidence'],'preview_only')
    def test_errors(self):
        for code in [401,403,404,429,500]:
            with patch.object(p.http.client,'HTTPSConnection') as conn:
                conn.return_value.getresponse.return_value.status=code
                with self.assertRaises(p.Unavailable): p.preview(ig)
                conn.return_value.close.assert_called_once()
                self.assertNotIn("Cookie",conn.return_value.request.call_args.kwargs['headers'])
    def test_size_limit(self):
        with patch.object(p.http.client,'HTTPSConnection') as conn:
            resp=conn.return_value.getresponse.return_value
            resp.status=200
            resp.headers.get_content_type.return_value="text/html"
            resp.getheader.return_value="identity"
            resp.read.return_value=b'a'*(p.MAX_BYTES+1)
            with self.assertRaisesRegex(p.Unavailable,'page_too_large'): p.preview(ig)
class TestYouTube(unittest.TestCase):
    code = "Example_id1"
    short = "https://www.youtube.com/shorts/" + code
    watch = "https://www.youtube.com/watch?v=" + code
    record = {"type":"video","provider_name":"YouTube","title":"Sample video","author_name":"Channel",
              "html":"<iframe src='https://example.org/demo'></iframe>","thumbnail_url":"https://example.org/a"}

    def test_formats(self):
        for root in ("www.youtube.com", "youtube.com", "m.youtube.com"):
            for path,expected in [("/watch?list=abc&v="+self.code,self.watch),
                                  ("/shorts/"+self.code+"/?si=secret",self.short)]:
                self.assertEqual(p.normalize("https://"+root+path),("youtube",expected,self.code))
        self.assertEqual(p.normalize("https://youtu.be/"+self.code+"?si=token")[1],self.watch)
        self.assertEqual(p.normalize("https://youtu.be/Ax_4567-9bC")[2],"Ax_4567-9bC")

    def test_times_and_idempotence(self):
        for tail,n in [("&t=1h2m3s",3723),("&start=7",7),("#t=1m20s",80),("&t=0",0),("&t=29s",29)]:
            obs=p.normalize(self.watch+tail)
            self.assertEqual(obs[1],self.watch+"&t="+str(n)+"s")
            self.assertEqual(p.normalize(obs[1]),obs)
        self.assertEqual(p.normalize(self.short+"?is=token&t=2m")[1],self.short+"?t=120s")

    def test_ambiguous_or_invalid(self):
        f=Mock()
        for url in [self.watch+"&v="+self.code,self.watch+"&%76=a",self.short+"?v="+self.code,
                    self.short+"/path", self.short+"%2f", self.watch+"?t=5",
                    self.watch+"&t=1&start=2",self.watch+"&t=5#t=6",self.watch+"&t=99999h",
                    self.watch+"&t=-20",self.watch+"&t=5.2s",self.watch+"&t=",self.watch+"&t=1%0a",
                    self.watch+"&x=1"*67, "https://www.youtube.com/playlist?list=X",
                    "https://www.youtube.com/redirect?q="+self.watch,
                    "https://youtube.com/watch?list=a", "https://youtu.be/short",
                    "https://youtube.com@evil.net/shorts/"+self.code,
                    "https://youtube.com.evil.net/shorts/"+self.code,
                    "https://youtu.be:443/"+self.code, "http://youtu.be/"+self.code]:
            with self.subTest(url=url), self.assertRaises(p.Unavailable):
                p.preview(url,f)
        f.assert_not_called()

    def test_resolve_no_network(self):
        with patch.object(p.http.client,"HTTPSConnection") as conn:
            result=p.resolve(self.short+"?is=PRIVATE")
            conn.assert_not_called()
        self.assertNotIn('PRIVATE',str(result))
        self.assertEqual(result["evidence"],"url_only")
        self.assertFalse(result["video_observed"] or result["audio_observed"])

    def test_preview_only(self):
        with patch.object(p.http.client,"HTTPSConnection") as conn:
            r=conn.return_value.getresponse.return_value
            r.status=200
            r.headers.get_content_type.return_value="application/json"
            r.getheader.return_value="identity"
            r.read.return_value=p.json.dumps(self.record).encode()
            data=p.preview(self.short+"?si=PRIVATE&list=LIST&t=90")
            conn.assert_called_once_with("www.youtube.com",timeout=12)
            req=conn.return_value.request.call_args
            self.assertEqual(req.args,("GET","/oembed?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3D"+self.code+"&format=json"))
            self.assertNotIn("Cookie",req.kwargs["headers"])
            r.read.assert_called_once_with(65537)
            conn.return_value.close.assert_called_once()
        self.assertNotIn('example.org',str(data))
        self.assertEqual(data["untrusted_post_data"],{"title":"Sample video","author_name":"Channel"})
        self.assertEqual(data["evidence"],"preview_only")
        self.assertFalse(data["audio_observed"] or data["video_observed"] or data["images_observed"])

    def test_bad_metadata(self):
        for body in ['<html>login</html>', '[]', '{}', 'null', p.json.dumps({**self.record,"provider_name":"Fake"}),
                     p.json.dumps({**self.record,"title":""}),p.json.dumps({**self.record,"type":"link"})]:
            with self.assertRaises(p.Unavailable):p.preview(self.watch,lambda _: (None,body))

    def test_http_redirects(self):
        with patch.object(p.http.client,"HTTPSConnection") as conn:
            r=conn.return_value.getresponse.return_value
            r.status=302
            r.getheader.return_value="/reel/Sample_Reel/"
            self.assertEqual(p.read_page(ig),(ig,None))
            r.getheader.return_value=self.watch
            with self.assertRaisesRegex(p.Unavailable,"unexpected_redirect"):p.preview(self.watch)
            with self.assertRaisesRegex(p.Unavailable,"other_post"):p.preview(ig)
            self.assertEqual(conn.call_count,3)

    def test_server_failures(self):
        for status,mime,size in [(200,'text/html',0),(200,'application/json',65537),(403,'text/html',0),(429,'text/plain',0)]:
            with patch.object(p.http.client,'HTTPSConnection') as conn:
                r=conn.return_value.getresponse.return_value
                r.status=status
                r.headers.get_content_type.return_value=mime
                r.getheader.return_value="identity"
                r.read.return_value=b'x'*size
                with self.assertRaises(p.Unavailable):p.preview(self.watch)
                conn.return_value.close.assert_called_once()

if __name__ == '__main__':
    unittest.main()
