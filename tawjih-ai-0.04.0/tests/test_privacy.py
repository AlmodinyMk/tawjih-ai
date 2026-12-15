"""A file tagged private never leaves this computer through the semantic
index, and the policy's allow_network applies to embedders as it applies
to models."""

import json
import os
from unittest import mock

from test_plus import Plus

from tawjihlib import outputs as O
from tawjihlib import plus as P


class Privacy(Plus):
    def setUp(self):
        super().setUp()
        self.fill("1.1", reading="The secret recipe of the house, kept "
                  "only here.")
        st = self.store()
        n = st.nodes[st.resolve("1.1")]
        n.tags = ["private"]
        st.save(n)
        self.sent = []

    def embed(self, texts, model):
        self.sent += texts
        return [[1.0, 0.0] for _ in texts]

    def index(self, backend, env):
        with mock.patch.dict(O.EMBEDDERS, {backend: self.embed}), \
                mock.patch.dict(os.environ, env):
            return self.cli("index", "--backend", backend)


class TestIndex(Privacy):
    def test_remote_embedder_gets_no_private_file(self):
        code, _, err = self.index("openai", {
            "TAWJIH_BASE_URL": "https://api.example.com/v1"})
        self.assertEqual(code, 0, err)
        self.assertIn("private file(s) left out", err)
        self.assertFalse(any("secret recipe" in t for t in self.sent))
        self.assertTrue(any("opening of the book" in t for t in self.sent))

    def test_local_embedder_gets_it(self):
        self.index("ollama", {"OLLAMA_HOST": "http://127.0.0.1:11434"})
        self.assertTrue(any("secret recipe" in t for t in self.sent))

    def test_ollama_elsewhere_is_not_local(self):
        self.index("ollama", {"OLLAMA_HOST": "gpu-box.example.com:11434"})
        self.assertFalse(any("secret recipe" in t for t in self.sent))


class TestPolicy(Privacy):
    def test_no_network_refuses_any_embedder(self):
        self.cli("policy", "set", "--allow-network", "false")
        code, _, err = self.index("ollama", {
            "OLLAMA_HOST": "http://127.0.0.1:11434"})
        self.assertNotEqual(code, 0)
        self.assertIn("allows no network", err)
        self.assertEqual(self.sent, [])

    def test_local_only_refuses_a_remote_embedder(self):
        self.cli("policy", "set", "--allow-network", "local")
        code, _, err = self.index("openai", {
            "TAWJIH_BASE_URL": "https://api.example.com/v1"})
        self.assertNotEqual(code, 0)
        self.assertIn("only providers on this computer", err)
        code, _, _ = self.index("ollama", {
            "OLLAMA_HOST": "http://127.0.0.1:11434"})
        self.assertEqual(code, 0)

    def test_query_falls_back_to_words_when_the_policy_says_no(self):
        self.index("ollama", {"OLLAMA_HOST": "http://127.0.0.1:11434"})
        self.cli("policy", "set", "--allow-network", "false")
        self.sent.clear()
        with mock.patch.dict(O.EMBEDDERS, {"ollama": self.embed}):
            found = P.query_passages(self.store(), "secret recipe")
        self.assertEqual(self.sent, [])         # the question stayed here
        self.assertTrue(found)
        data = json.loads((self.root / "index" / "embeddings.json"
                           ).read_text(encoding="utf-8"))
        self.assertEqual(data["backend"], "ollama")
