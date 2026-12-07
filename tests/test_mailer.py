"""Mailer client tests with a mocked HTTP transport (no server needed)."""
import unittest

import httpx

from vyuh_mcp.mailer import MailerClient, MailerError


def transport(handler):
    return httpx.MockTransport(handler)


class MailerTest(unittest.TestCase):
    def test_list_inbox(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers["Authorization"], "Bearer tok")
            self.assertEqual(request.url.path, "/api/v1/inbox")
            self.assertEqual(request.url.params["q"], "alice")
            return httpx.Response(200, json={
                "messages": [{"uid": "1", "sender": "a@x.y",
                              "subject": "Hi", "date": "today"}],
                "page": 1})
        client = MailerClient("http://x", "tok",
                              transport=transport(handler))
        try:
            body = client.list_inbox(query="alice")
        finally:
            client.close()
        self.assertEqual(body["messages"][0]["uid"], "1")

    def test_get_message(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/api/v1/inbox/7")
            return httpx.Response(200, json={
                "uid": "7", "sender": "a@x.y", "recipient": "me@x.y",
                "subject": "Hi", "date": "today", "body_text": "hello"})
        client = MailerClient("http://x", "tok",
                              transport=transport(handler))
        try:
            body = client.get_message("7")
        finally:
            client.close()
        self.assertEqual(body["body_text"], "hello")

    def test_send(self):
        seen = {}

        def handler(request: httpx.Request) -> httpx.Response:
            import json as jsonlib
            seen.update(jsonlib.loads(request.content))
            self.assertEqual(request.url.path, "/api/v1/send")
            return httpx.Response(200, json={"ok": True})
        client = MailerClient("http://x", "tok",
                              transport=transport(handler))
        try:
            body = client.send(to="b@x.y", subject="s", body="b")
        finally:
            client.close()
        self.assertEqual(body, {"ok": True})
        self.assertEqual(seen, {"to": "b@x.y", "subject": "s", "body": "b",
                                "include_signature": True})

    def test_send_reply(self):
        seen = {}

        def handler(request: httpx.Request) -> httpx.Response:
            import json as jsonlib
            seen.update(jsonlib.loads(request.content))
            return httpx.Response(200, json={"ok": True})
        client = MailerClient("http://x", "tok", transport=transport(handler))
        try:
            client.send(to="b@x.y", in_reply_to="<m1@x.y>",
                        include_signature=False)
        finally:
            client.close()
        self.assertEqual(seen["in_reply_to"], "<m1@x.y>")
        self.assertIs(seen["include_signature"], False)

    def test_trash_message(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "DELETE")
            self.assertEqual(request.url.path, "/api/v1/inbox/9")
            self.assertEqual(request.headers["authorization"], "Bearer tok")
            return httpx.Response(200, json={"ok": True})
        client = MailerClient("http://x", "tok", transport=transport(handler))
        try:
            self.assertEqual(client.trash_message("9"), {"ok": True})
        finally:
            client.close()

    def test_http_errors_raise(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"detail": "invalid API token"})
        client = MailerClient("http://x", "bad",
                              transport=transport(handler))
        try:
            with self.assertRaises(MailerError) as ctx:
                client.list_inbox()
        finally:
            client.close()
        self.assertEqual(ctx.exception.status, 401)
        self.assertIn("invalid API token", ctx.exception.detail)


if __name__ == "__main__":
    unittest.main()
