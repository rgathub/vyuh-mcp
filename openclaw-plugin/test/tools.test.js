import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { after, before, beforeEach, test } from "node:test";
import { createVyuhTools, resolveConfig } from "../tools.js";

let server, config, seen, reply;

before(async () => {
  server = createServer(async (req, res) => {
    let body = "";
    for await (const chunk of req) body += chunk;
    seen.push({ method: req.method, url: req.url, auth: req.headers.authorization, body });
    res.writeHead(reply.status, { "content-type": "application/json", ...reply.headers });
    res.end(reply.body);
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  config = { apiToken: " vyuh_test ", baseUrl: `http://127.0.0.1:${server.address().port}/` };
});
after(() => server.close());
beforeEach(() => {
  seen = [];
  reply = { status: 200, body: '{"ok":true}' };
});

const run = (name, params, cfg = config) =>
  createVyuhTools(() => cfg).find((t) => t.name === name).execute("call-1", params);

test("tool names match the manifest", () => {
  const manifest = JSON.parse(readFileSync(new URL("../openclaw.plugin.json", import.meta.url)));
  const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url)));
  assert.deepEqual(createVyuhTools(() => config).map((t) => t.name), manifest.contracts.tools);
  assert.equal(manifest.version, pkg.version);
});

test("list sends the token and encodes the query", async () => {
  reply.body = '{"messages":[],"page":2,"has_more":false}';
  const result = await run("vyuh_list_inbox", { page: 2, query: "a&b" });
  assert.deepEqual(result.details, { messages: [], page: 2, has_more: false });
  assert.deepEqual(JSON.parse(result.content[0].text), result.details);
  assert.equal(seen[0].url, "/api/v1/inbox?page=2&q=a%26b");
  assert.equal(seen[0].auth, "Bearer vyuh_test");
});

test("read and trash address one message", async () => {
  await run("vyuh_read_message", { uid: "7" });
  await run("vyuh_trash_message", { uid: "7" });
  assert.deepEqual(seen.map((s) => `${s.method} ${s.url}`), [
    "GET /api/v1/inbox/7",
    "DELETE /api/v1/inbox/7",
  ]);
});

test("a uid cannot reach another path", async () => {
  await assert.rejects(run("vyuh_trash_message", { uid: "../send" }), /uid must be a number/);
  assert.equal(seen.length, 0);
});

test("send defaults and reply threading", async () => {
  await run("vyuh_send_email", { to: "a@example.com" });
  await run("vyuh_send_email", { to: "a@example.com", in_reply_to: "<1@x>", include_signature: false });
  assert.deepEqual(JSON.parse(seen[0].body), {
    to: "a@example.com", subject: "", body: "", include_signature: true,
  });
  assert.equal(JSON.parse(seen[1].body).in_reply_to, "<1@x>");
  assert.equal(JSON.parse(seen[1].body).include_signature, false);
});

test("a reply to an inbox uid is refused", async () => {
  for (const uid of ["7", " 7 ", "<7>"]) {
    await assert.rejects(
      run("vyuh_send_email", { to: "a@example.com", in_reply_to: uid }),
      /not sent.*message_id/,
    );
  }
  assert.equal(seen.length, 0);
});

test("the tools explain the fields agents get", () => {
  const about = (name) => createVyuhTools(() => config).find((t) => t.name === name).description;
  for (const field of ["body_source", "body_truncated", "message_id"]) {
    assert.ok(about("vyuh_read_message").includes(field), field);
  }
  assert.match(about("vyuh_send_email"), /not the uid/);
  // Text can also be missing because some HTML could not be read.
  assert.match(about("vyuh_read_message"), /some text is missing/);
  assert.doesNotMatch(about("vyuh_read_message"), /only the start/);
  // The web app cuts plain text at the same length.
  assert.doesNotMatch(about("vyuh_read_message"), /web app/);
});

test("API errors carry a hint and never the token", async () => {
  reply = { status: 401, body: '{"detail":"invalid API token"}' };
  await assert.rejects(run("vyuh_list_inbox", {}), (err) => {
    assert.match(err.message, /401: invalid API token \(.*mint a new one/);
    assert.doesNotMatch(err.message, /vyuh_test/);
    return true;
  });
});

test("redirects are refused", async () => {
  reply = { status: 302, body: "", headers: { location: "/elsewhere" } };
  await assert.rejects(run("vyuh_list_inbox", {}));
  assert.equal(seen.length, 1);
});

test("configuration", async () => {
  assert.equal(resolveConfig({ apiToken: "t" }).origin, "https://vyuh.us");
  assert.throws(() => resolveConfig({ apiToken: "t", baseUrl: "http://vyuh.us" }), /https/);
  await assert.rejects(run("vyuh_list_inbox", {}, {}), /not set up/);
});
