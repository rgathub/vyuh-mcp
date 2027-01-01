"""Server tool tests with a fake mailer (no HTTP, no browser)."""
import unittest

from vyuh_mcp import server
from mcp.server.mcpserver.exceptions import ToolError

from vyuh_mcp.mailer import MailerError


class FakeMailer:
    def __init__(self, fail=None):
        self.fail = fail
        self.order = ("1", "2")
        self.sent = []
        self.trashed = []

    def _maybe_fail(self):
        if self.fail is not None:
            raise MailerError(*self.fail)

    def list_inbox(self, page=1, query=""):
        self._maybe_fail()
        assert page >= 1
        return {"messages": [{"uid": uid, "sender": self.MESSAGES[uid]["sender"],
                              "subject": "Hi", "date": "t"}
                             for uid in self.order],
                "page": page}

    # Two mails with the same subject, as the API returns them.
    MESSAGES = {
        "1": {"sender": "a@x.y", "message_id": "<older@x.y>"},
        "2": {"sender": "c@x.y", "message_id": "<newer@x.y>"},
        "3": {"sender": "d@x.y", "message_id": ""},
        "4": {"sender": "e@x.y", "message_id": "<html@x.y>",
              "body_text": "", "body_source": "html"},
        "5": {"sender": "f@x.y", "message_id": "<blank@x.y>",
              "body_text": "", "body_source": "none"},
    }

    def get_message(self, uid):
        self._maybe_fail()
        return {"uid": uid, "recipient": "me@x.y", "subject": "Hi",
                "date": "t", "body_text": "hello", "body_source": "plain",
                "body_truncated": False, **self.MESSAGES[uid]}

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

    def test_reply_goes_to_the_selected_message_in_either_list_order(self):
        for order in (("1", "2"), ("2", "1")):
            for sender, message_id in (("a@x.y", "<older@x.y>"),
                                       ("c@x.y", "<newer@x.y>")):
                with self.subTest(order=order, sender=sender):
                    server._client = FakeMailer()
                    server._client.order = order
                    listed = server.list_inbox()["messages"]
                    self.assertEqual([m["uid"] for m in listed], list(order))
                    self.assertEqual({m["subject"] for m in listed}, {"Hi"})
                    uid = next(m["uid"] for m in listed if m["sender"] == sender)
                    msg = server.read_inbox_message(uid=uid)
                    server.send_email(to=msg["sender"], subject="Re: Hi", body="b",
                                      in_reply_to=msg["message_id"])
                    self.assertEqual(server._client.sent,
                                     [(sender, "Re: Hi", "b", message_id, True)])

    def test_reply_to_an_inbox_uid_is_refused(self):
        for uid in ("1", " 42 ", "<7>"):
            with self.subTest(uid=uid), self.assertRaises(ToolError) as ctx:
                server.send_email(to="a@x.y", body="b", in_reply_to=uid)
            self.assertIn("message_id", str(ctx.exception))
            self.assertIn("not sent", str(ctx.exception))
        self.assertEqual(server._client.sent, [])

    def test_unusual_message_ids_are_sent(self):
        for mid in ("<123@x>", "123@x", "\u0667"):
            server.send_email(to="a@x.y", in_reply_to=mid)
        self.assertEqual([s[3] for s in server._client.sent],
                         ["<123@x>", "123@x", "\u0667"])

    def test_message_without_an_id_can_be_answered_unthreaded(self):
        msg = server.read_inbox_message(uid="3")
        server.send_email(to=msg["sender"], in_reply_to=msg["message_id"])
        self.assertEqual(server._client.sent[0][3], "")

    def test_html_only_and_blank_mail_look_different(self):
        self.assertEqual(server.read_inbox_message(uid="4")["body_source"], "html")
        self.assertEqual(server.read_inbox_message(uid="5")["body_source"], "none")

    def test_tools_explain_the_fields_agents_get(self):
        for field in ("body_source", "body_truncated", "message_id"):
            self.assertIn(field, server.read_inbox_message.__doc__)
        self.assertIn("not the uid", server.send_email.__doc__)
        # The web app cuts plain text at the same length.
        self.assertNotIn("web app", server.read_inbox_message.__doc__)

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
