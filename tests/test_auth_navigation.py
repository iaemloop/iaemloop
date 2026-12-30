"""Synthetic browser regressions: no credentials, custody, or remote requests.
Run with a Python containing playwright; uses installed Chrome by default.
"""
import functools
import http.server
import os
from pathlib import Path
import re
import threading
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
AUTH_FIXTURE = """
window.__signouts = 0;
window.supabase = {createClient: () => ({
  auth: {
    getUser: () => new Promise((resolve, reject) => {
      window.__resolveUser = () => {
        if (window.__authCase === 'error') reject(new Error('synthetic offline'));
        else resolve({data:{user:window.__authCase === 'anonymous' ? null : {id:'synthetic-user'}},error:null});
      };
    }),
    signOut: async () => {window.__signouts++;},
    onAuthStateChange: () => ({data:{subscription:{}}})
  },
  from: (table) => {
    const query = {select:()=>query, eq:()=>query, maybeSingle:async()=>({
      data: table === 'access_requests' ? {status:window.__authCase === 'revoked' ? 'rejected':'approved'} : null,
      error:null
    })}; return query;
  },
  rpc: async () => ({data:[],error:null})
})};
"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class AuthNavigationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = functools.partial(QuietHandler, directory=str(ROOT))
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = f'http://127.0.0.1:{cls.server.server_port}'
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(
            executable_path=os.environ.get('CHROME_BIN', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
            headless=True,
        )

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def session(self, case='approved'):
        context = self.browser.new_context()
        context.add_init_script(f"window.__authCase = '{case}';")
        def route(request):
            url = request.request.url
            if 'cdn.jsdelivr.net/npm/@supabase/supabase-js' in url:
                request.fulfill(status=200, content_type='application/javascript', body=AUTH_FIXTURE)
            elif url.startswith(self.origin):
                request.continue_()
            else:
                request.abort()  # Tests must never access real Auth, APIs or custody.
        context.route('**/*', route)
        self.addCleanup(context.close)
        return context.new_page()

    def wait_pending(self, page):
        page.wait_for_function('typeof window.__resolveUser === "function"')
        self.assertTrue(page.locator('[data-auth-loading]').is_visible())
        self.assertFalse(page.locator('[data-auth-pending-ui]').is_visible())
        for content in page.locator('.private-content').all():
            self.assertFalse(content.is_visible())
        self.assertIsNone(page.evaluate('document.documentElement.dataset.auth || null'))

    def test_private_routes_never_show_login_while_validating(self):
        routes = [p for p in (ROOT / 'privado').rglob('*.html')
                  if 'data-requires-approved-user' in p.read_text()]
        self.assertEqual(len(routes), 13)
        for path in routes:
            with self.subTest(route=str(path.relative_to(ROOT))):
                page = self.session()
                page.goto(self.origin + '/' + str(path.relative_to(ROOT)))
                self.wait_pending(page)
                page.evaluate('window.__resolveUser()')
                page.wait_for_function('document.documentElement.dataset.authState === "ready"')
                self.assertEqual(page.evaluate('document.documentElement.dataset.auth'), 'approved')
                self.assertFalse(page.locator('[data-requires-approved-user]').is_visible())
                self.assertTrue(page.locator('.private-content').first.is_visible())

    def test_anonymous_reveals_login_only_after_validation(self):
        page = self.session('anonymous')
        page.goto(self.origin + '/privado/carteira_besst.html')
        self.wait_pending(page)
        page.evaluate('window.__resolveUser()')
        page.wait_for_function('document.documentElement.dataset.authState === "ready"')
        self.assertTrue(page.locator('[data-requires-approved-user]').is_visible())
        self.assertFalse(page.locator('.private-content').is_visible())

    def test_login_redirect_is_approval_gated_and_has_no_form_flash(self):
        page = self.session()
        page.goto(self.origin + '/v2/area-privada.html?redirect=/privado/v2/index.html%3Fview%3Dtest%23overview')
        self.wait_pending(page)
        self.assertFalse(page.locator('form#login').is_visible())
        page.evaluate('window.__resolveUser()')
        page.wait_for_url('**/privado/v2/index.html?view=test#overview')
        self.wait_pending(page)

    def test_login_error_and_anonymous_fail_closed_but_form_remains_usable(self):
        for case in ['anonymous', 'error', 'revoked']:
            with self.subTest(case=case):
                page = self.session(case)
                page.goto(self.origin + '/v2/area-privada.html')
                self.wait_pending(page)
                page.evaluate('window.__resolveUser()')
                page.wait_for_function('document.documentElement.dataset.authState === "ready"')
                self.assertTrue(page.locator('form#login').is_visible())
                self.assertIsNone(page.evaluate('document.documentElement.dataset.auth || null'))

    def test_cross_tab_logout_during_validation_cannot_reapprove(self):
        page = self.session()
        page.goto(self.origin + '/privado/v2/index.html')
        self.wait_pending(page)
        # Prevent navigation only to inspect the outgoing page after invalidation.
        page.evaluate("window.addEventListener('iaemloop:session-invalidated',()=>{}); window.dispatchEvent(new StorageEvent('storage',{key:'iaemloop:last_activity_at',newValue:null}));")
        page.wait_for_url('**/v2/area-privada.html?*')
        self.wait_pending(page)
        self.assertIsNone(page.evaluate('document.documentElement.dataset.auth || null'))

    def test_revocation_and_validation_error_never_reveal_private_content(self):
        for case in ['revoked', 'error']:
            with self.subTest(case=case):
                page = self.session(case)
                page.goto(self.origin + '/privado/carteira_besst.html')
                self.wait_pending(page)
                page.evaluate('window.__resolveUser()')
                page.wait_for_url('**/v2/area-privada.html?*')
                self.wait_pending(page)
                self.assertIsNone(page.evaluate('document.documentElement.dataset.auth || null'))

    def test_expiry_while_approval_is_pending_cannot_approve(self):
        page = self.session()
        page.goto(self.origin + '/privado/carteira_besst.html')
        self.wait_pending(page)
        page.evaluate("localStorage.setItem('iaemloop:last_activity_at', String(Date.now()-600000)); window.__resolveUser();")
        page.wait_for_url('**/v2/area-privada.html?*')
        self.wait_pending(page)
        self.assertIsNone(page.evaluate('document.documentElement.dataset.auth || null'))

    def test_real_cross_tab_logout_clears_both_pages(self):
        first = self.session()
        first.goto(self.origin + '/privado/carteira_besst.html')
        self.wait_pending(first)
        first.evaluate('window.__resolveUser()')
        first.wait_for_function('document.documentElement.dataset.auth === "approved"')
        second = first.context.new_page()
        second.goto(self.origin + '/privado/carteira_magic_formula.html')
        self.wait_pending(second)
        second.evaluate('window.__resolveUser()')
        second.wait_for_function('document.documentElement.dataset.auth === "approved"')
        second.evaluate('void window.IAEMLOOPAuth.logout()')
        first.wait_for_url('**/v2/area-privada.html?*')
        second.wait_for_url('**/v2/area-privada.html')
        self.assertIsNone(first.evaluate('document.documentElement.dataset.auth || null'))
        self.assertIsNone(second.evaluate('document.documentElement.dataset.auth || null'))

    def test_recovery_error_reveals_recovery_form_without_auto_redirect(self):
        page = self.session()
        page.goto(self.origin + '/v2/area-privada.html?error=access_denied&error_description=expired')
        page.wait_for_function('document.documentElement.dataset.authState === "ready"')
        self.assertTrue(page.locator('form#senha').is_visible())
        self.assertFalse(page.locator('[data-auth-loading]').is_visible())
        self.assertIn('inválido ou expirou', page.locator('[data-auth-status]').inner_text())
        self.assertIsNone(page.evaluate('document.documentElement.dataset.auth || null'))

    def test_labels_and_identifiers(self):
        for path in ROOT.rglob('*.html'):
            html = path.read_text()
            self.assertNotRegex(html, r'(?i)observat[oó]rio', str(path))
            if 'iaemloop-auth.js?' in html or '/v2/auth.js?' in html:
                self.assertIn('data-auth-bootstrap', html, str(path))
                self.assertIn('data-auth-pending-ui', html, str(path))
        self.assertTrue((ROOT / 'css/v2/observatory.css').exists())
        self.assertIn('data-private-page="besst_b3"', (ROOT / 'privado/carteira_besst.html').read_text())


if __name__ == '__main__':
    unittest.main(verbosity=2)
