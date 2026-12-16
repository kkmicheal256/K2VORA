import json
import unittest
from k2vora.ai_assistant import K2VORAAssistant


class AssistantTests(unittest.TestCase):
    def test_ask_sends_context_and_remembers_turn(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"choices":[{"message":{"content":"Prepare the service outline."}}]}'
        seen = {}
        def opener(request, timeout):
            seen["body"] = json.loads(request.data.decode("utf-8"))
            return Response()
        assistant = K2VORAAssistant(api_key="test", opener=opener)
        answer = assistant.ask("Help plan Sunday", "Church: Sample Ministry")
        self.assertEqual(answer, "Prepare the service outline.")
        self.assertIn("Sample Ministry", seen["body"]["messages"][0]["content"])
        self.assertEqual(len(assistant.history), 2)

    def test_requires_api_key(self):
        with self.assertRaises(RuntimeError):
            K2VORAAssistant(api_key="").ask("Hello")


if __name__ == "__main__":
    unittest.main()
