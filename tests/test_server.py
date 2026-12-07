"""Server tool tests with a fake mailer (no HTTP, no browser)."""
import unittest

from vyuh_mcp import server
from mcp.server.mcpserver.exceptions import ToolError

from vyuh_mcp.mailer import MailerError


class FakeMailer:
    def __init__(self, fail=None):
        self.fail = fail
        self.sent = []
        self.trashed = []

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

    def trash_message(self, uid):
        self._maybe_fail()
        self.trashed.append(uid)
        return {"ok": True}

    def send(self, to, subject="", body="", in_reply_to="",
             include_signature=True):
        self._maybe_fail()
        self.sent.append((to, subject, body, in_reply_to, include_signature))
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
        self.assertEqual(server._client.sent, [("b@x.y", "s", "b", "", True)])

    def test_send_reply_without_signature(self):
        server.send_email(to="b@x.y", subject="Re: s", body="b",
                          in_reply_to="<m1@x.y>", include_signature=False)
        self.assertEqual(server._client.sent,
                         [("b@x.y", "Re: s", "b", "<m1@x.y>", False)])

    def test_trash_inbox_message(self):
        body = server.trash_inbox_message(uid="9")
        self.assertEqual(body, {"ok": True})
        self.assertEqual(server._client.trashed, ["9"])

    def test_mailer_errors_surface(self):
        server._client = FakeMailer(fail=(429, "send rate limit reached"))
        with self.assertRaises(ToolError) as ctx:
            server.send_email(to="b@x.y")
        self.assertIn("429", str(ctx.exception))

    def test_terms_error_tells_the_agent_what_to_do(self):
        server._client = FakeMailer(fail=(403, "accept the terms first"))
        with self.assertRaises(ToolError) as ctx:
            server.list_inbox()
        self.assertIn("Terms of Service", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
