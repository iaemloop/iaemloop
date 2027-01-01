"""Prevent new editorial sources from remaining a second public article."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from bs4 import BeautifulSoup
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('v2_blog_build', ROOT / 'v2/tools/build.py')
assert spec is not None and spec.loader is not None
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

def valid_redirect(text, slug):
    head = BeautifulSoup(text, 'html.parser').head
    target = 'https://iaemloop.com.br/v2/blog/posts/' + slug
    return (head.find('link', rel='canonical', href=target) is not None
            and head.find('meta', attrs={'name': 'robots', 'content': 'noindex,follow'}) is not None
            and head.find('meta', attrs={'http-equiv': 'refresh'}) is not None
            and any('location.replace' in s.get_text() for s in head.find_all('script')))

class BlogRedirectTest(unittest.TestCase):
    def test_new_editorial_source_has_complete_redirect(self):
        slug = '2027-01-01-adbe-adobe-semana-extra-crescimento-2027.html'
        self.assertTrue(valid_redirect((ROOT / 'blog/posts' / slug).read_text(), slug))

    def test_missing_redirect_is_rejected_and_writer_preserves_body(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as directory:
            path = Path(directory) / 'new.html'
            source = '<html><head><title>New</title></head><body><article><h1>Evidence</h1></article></body></html>'
            path.write_text(source)
            self.assertFalse(valid_redirect(source, 'new.html'))
            build.apply_legacy_redirect(path, '/v2/blog/posts/new.html')
            self.assertTrue(valid_redirect(path.read_text(), 'new.html'))
            self.assertIn('<article><h1>Evidence</h1></article>', path.read_text())
            once = path.read_text()
            build.apply_legacy_redirect(path, '/v2/blog/posts/new.html')
            self.assertEqual(once, path.read_text())
