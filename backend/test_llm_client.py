import io
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib import error

import llm_client


class LlmClientTests(unittest.TestCase):
    def test_gemini_uses_longer_timeout_and_transient_retries(self):
        interactions = types.SimpleNamespace(
            create=Mock(return_value=types.SimpleNamespace(output_text='{"ok": true}'))
        )
        client = types.SimpleNamespace(interactions=interactions)
        client_factory = Mock(return_value=client)
        google_module = types.ModuleType("google")
        genai_module = types.ModuleType("google.genai")
        types_module = types.ModuleType("google.genai.types")
        genai_module.Client = client_factory
        types_module.HttpOptions = Mock(return_value="http options")
        types_module.HttpRetryOptions = Mock(return_value="retry options")
        google_module.genai = genai_module

        with (
            patch.dict(
                sys.modules,
                {
                    "google": google_module,
                    "google.genai": genai_module,
                    "google.genai.types": types_module,
                },
            ),
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False),
        ):
            result = llm_client.gemini("test prompt")

        self.assertEqual(result, {"ok": True})
        types_module.HttpOptions.assert_called_once_with(
            timeout=90000,
            retry_options="retry options",
        )
        types_module.HttpRetryOptions.assert_called_once_with(attempts=3)

    def test_groq_retries_rate_limit_and_uses_supported_default_model(self):
        class FakeResponse(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                self.close()

        rate_limit = error.HTTPError(
            "https://api.groq.com",
            429,
            "rate limited",
            {},
            io.BytesIO(b'{"error":"retry"}'),
        )
        response = FakeResponse(
            json.dumps({"choices": [{"message": {"content": '{"ok": true}'}}]}).encode()
        )
        urlopen = Mock(side_effect=[rate_limit, response])

        with (
            patch.dict(
                os.environ,
                {"GROQ_API_KEY": "test-key"},
                clear=True,
            ),
            patch.object(llm_client.request, "urlopen", urlopen),
            patch.object(llm_client.time, "sleep"),
        ):
            result = llm_client.groq("test prompt")

        self.assertEqual(result, {"ok": True})
        self.assertEqual(urlopen.call_count, 2)
        request = urlopen.call_args_list[0].args[0]
        self.assertEqual(request.headers["Authorization"], "Bearer test-key")
        self.assertEqual(
            json.loads(request.data)["model"],
            "openai/gpt-oss-120b",
        )
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 60)

    def test_llm_falls_back_after_both_providers_fail(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch.object(llm_client, "CACHE", Path(temp_dir)),
                patch.object(llm_client, "gemini", side_effect=RuntimeError("unavailable")),
                patch.object(llm_client, "groq", side_effect=RuntimeError("unavailable")),
            ):
                result = llm_client.call_llm_json(
                    "test",
                    "prompt",
                    {"topic": "circuits"},
                    lambda _payload: {"value": "rules"},
                    lambda item: item,
                )

        self.assertEqual(result, {"value": "rules"})


if __name__ == "__main__":
    unittest.main()
