import json
import os
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
import httpx

from veriscope.api import app
from veriscope.agents import chat


class ChatTests(TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        index = app.Index([("paper.pdf", 7, "SchNet uses continuous filters")])
        self.enterContext(patch.object(app, "index", index))
        self.enterContext(patch.dict(os.environ, OPENAI_API_KEY="test-key", PAPERTRACE_OPENAI_MODEL="demo"))
        self.body = dict(question="SchNet filters?", provider="openai", allow_external=True)

    def ask(self, **fields):
        return self.client.post("/chat?mode=bm25", json=self.body | fields)

    def events(self, **fields):
        return [json.loads(s) for s in self.ask(**fields).iter_lines()]

    def test_config_and_consent(self):
        self.assertNotIn("test-key", self.client.get("/providers").text)
        self.assertEqual(self.ask(allow_external=False).status_code, 403)
        self.assertEqual(self.ask(url="external").status_code, 422)
        self.assertEqual(self.ask(history=[dict(question="q", answer="a")]*4).status_code, 422)

    def test_no_evidence_no_call(self):
        with patch("veriscope.agents.chat.generate") as llm:
            self.assertEqual(self.events(question="absent")[-1]["type"], "abstain")
            llm.assert_not_called()

    def test_history_and_citations(self):
        with patch("veriscope.agents.chat.generate",return_value=["continuous [","1]"]) as llm:
            result = self.events(question="which?", history=[dict(question="SchNet",answer="filters [9]")])
            self.assertNotIn("[9]", llm.call_args.args[2])
            self.assertEqual([r["type"] for r in result], ["sources","delta","delta","usage","done"])
            self.assertEqual(result[-1]["citations"], [dict(id=1,file="paper.pdf",page=7)])

    def test_bad_citations(self):
        for answer in ("a","a [0]","a [1] [9]","a [1,2]", "UNKNOWN", "[1]"):
            with patch("veriscope.agents.chat.generate",return_value=[answer]):
                self.assertEqual(self.events()[-1]["type"], "abstain")

    def test_ollama(self):
        usage = {}
        parts = list(chat.decode(['{"message":{"content":"ok"},"done":true,"eval_count":1}'], "ollama", usage))
        self.assertEqual(parts, ["ok"])
        self.assertEqual(usage["output"],1)

    def test_claude(self):
        usage = {}
        parts = list(chat.decode(['data: {"type":"message_start","message":{"usage":{"input_tokens":2}}}',
                                  'data: {"delta":{"text":"yes"}}',
                                  'data: {"usage":{"output_tokens":4}}',
                                  'data: {"type":"message_stop"}'], "anthropic", usage))
        self.assertEqual("".join(parts), "yes")
        self.assertEqual(usage, dict(input=2,output=4))

    def test_mistral_and_interruption(self):
        lines = ['data: {"choices":[{"delta":{"content":"abc"}}]}']
        self.assertEqual(list(chat.decode(lines+["data: [DONE]"], "mistral", {})),["abc"])
        with self.assertRaises(chat.ChatError):
            list(chat.decode(lines, "openai", {}))

    def test_retry_and_cost(self):
        seen = []
        def send(request):
            seen.append(request)
            if len(seen)==1:
                return httpx.Response(429,headers={"retry-after":"0"})
            return httpx.Response(200,text='data: {"choices":[{"delta":{"content":"yes [1]"}}],"usage":{"prompt_tokens":20,"completion_tokens":5}}\n\ndata: [DONE]\n')
        client = httpx.Client(transport=httpx.MockTransport(send))
        with patch("veriscope.agents.chat.httpx.Client", return_value=client), patch.dict(os.environ,
              PAPERTRACE_OPENAI_INPUT_USD_PER_M="2",PAPERTRACE_OPENAI_OUTPUT_USD_PER_M="4"):
            data = self.events()
        self.assertEqual(len(seen),2)
        self.assertEqual(data[-2]["usd"],0.00006)
        self.assertNotIn("test-key", str(data))
        self.assertNotIn("paper.pdf",seen[0].content.decode())

    def test_error_is_sanitized(self):
        with patch("veriscope.agents.chat.generate",side_effect=httpx.ConnectError("test-key")):
            result = self.events()
            self.assertEqual(result[-1]["type"], "error")
            self.assertNotIn("test-key",str(result))
