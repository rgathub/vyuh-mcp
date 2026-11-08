"""Server tool tests with a fake mailer (no HTTP, no browser)."""
import unittest

from vyuh_mcp import server
from vyuh_mcp.mailer import MailerError


class FakeMailer:
    def __init__(self, fail=None):
        self.fail = fail
        self.sent = []

    def _maybe_fail(self):
        if self.fail is not None:
            raise MailerError(*self.fail)

    def list_inbox(self, page=1, query=""):
        self._maybe_fail()
        assert page >= 1
        return {"messages": [{"uid": "1", "sender": "a@x.y",
                              "subject": "Hi", "date": "t"}],
                "page": page}

    def get_message(self, uid):
        self._maybe_fail()
        return {"uid": uid, "sender": "a@x.y", "recipient": "me@x.y",
                "subject": "Hi", "date": "t", "body_text": "hello"}

    def send(self, to, subject="", body=""):
        self._maybe_fail()
        self.sent.append((to, subject, body))
        return {"ok": True}


class ServerToolTest(unittest.TestCase):
    def setUp(self):
        self._prev = server._client
        server._client = FakeMailer()

    def tearDown(self):
        server._client = self._prev

    def test_list_inbox(self):
        body = server.list_inbox(page=1, query="")
        self.assertTrue(body["ok"])
        self.assertEqual(body["messages"][0]["uid"], "1")

    def test_read_inbox_message(self):
        body = server.read_inbox_message(uid="1")
        self.assertTrue(body["ok"])
        self.assertEqual(body["body_text"], "hello")

    def test_send_email(self):
        body = server.send_email(to="b@x.y", subject="s", body="b")
        self.assertEqual(body, {"ok": True})
        self.assertEqual(server._client.sent, [("b@x.y", "s", "b")])

    def test_mailer_errors_surface(self):
        server._client = FakeMailer(fail=(429, "send rate limit reached"))
        with self.assertRaises(RuntimeError) as ctx:
            server.send_email(to="b@x.y")
        self.assertIn("429", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
