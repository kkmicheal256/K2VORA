import tempfile
import unittest
from pathlib import Path

from k2vora.voice import (Transcript, transcribe_for_audience, OpenAIWhisperTranscriber,
                          OpenAITextTranslator, MicrophoneCapture, detect_bible_reference, whisper_language_hint)
from k2vora.finance import MinistryDatabase


class FakeTranscriber:
    def transcribe(self, audio_path, language="auto"):
        return Transcript("For God so loved the world", "en", "fake")


class FakeTranslator:
    def __init__(self): self.calls = 0
    def translate(self, text, language, target_languages):
        self.calls += 1
        return {code: "Katonda yayagala nnyo ensi" for code in target_languages}


class FakeInputStream:
    def __init__(self, callback, fail_start=False):
        self.callback = callback
        self.fail_start = fail_start
        self.closed = False
        self.stopped = False
    def start(self):
        if self.fail_start:
            raise RuntimeError("device busy")
        self.callback(b"\\x01\\x00" * 1600, 1600, None, None)
    def stop(self): self.stopped = True
    def close(self): self.closed = True


class MicrophoneCaptureTests(unittest.TestCase):
    def test_capture_start_read_stop_and_restart(self):
        streams = []
        def factory(**kwargs):
            stream = FakeInputStream(kwargs["callback"])
            streams.append(stream)
            return stream
        capture = MicrophoneCapture(max_chunks=3, stream_factory=factory)
        capture.start()
        self.assertTrue(capture.running)
        self.assertEqual(len(capture.read_chunk(timeout=0.1)), 3200)
        capture.stop()
        self.assertFalse(capture.running)
        self.assertTrue(streams[0].closed)
        capture.start()
        capture.stop()
        self.assertTrue(streams[1].closed)

    def test_failed_start_releases_stream_and_allows_retry(self):
        streams = []
        def factory(**kwargs):
            stream = FakeInputStream(kwargs["callback"], fail_start=not streams)
            streams.append(stream)
            return stream
        capture = MicrophoneCapture(stream_factory=factory)
        with self.assertRaisesRegex(RuntimeError, "device busy"):
            capture.start()
        self.assertTrue(streams[0].closed)
        self.assertFalse(capture.running)
        capture.start()
        self.assertTrue(capture.running)
        capture.stop()

class VoiceTests(unittest.TestCase):
    def test_whisper_language_hints_only_use_supported_codes(self):
        self.assertEqual(whisper_language_hint("sw"), "sw")
        self.assertEqual(whisper_language_hint("tg"), "tg")
        self.assertIsNone(whisper_language_hint("lg"))
        self.assertIsNone(whisper_language_hint("auto"))

    def test_single_language_never_calls_translation(self):
        translator = FakeTranslator()
        result = transcribe_for_audience(FakeTranscriber(), "unused", "auto",
                                         "single_language", translator)
        self.assertEqual(result["translations"], {})
        self.assertEqual(translator.calls, 0)

    def test_multilingual_calls_translation(self):
        translator = FakeTranslator()
        result = transcribe_for_audience(FakeTranscriber(), "unused", "auto",
                                         "multilingual_translation", translator, ["lg"])
        self.assertEqual(result["translations"]["lg"], "Katonda yayagala nnyo ensi")
        self.assertEqual(translator.calls, 1)

    def test_multilingual_requires_provider(self):
        with self.assertRaises(RuntimeError):
            transcribe_for_audience(FakeTranscriber(), "unused", mode="multilingual_translation")


    def test_detects_numeric_bible_reference(self):
        self.assertEqual(detect_bible_reference("Please read John 3:16 today."),
                         ("John", 3, 16))

    def test_translation_provider_returns_requested_languages(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self):
                return b'{"choices":[{"message":{"content":"{\\\"lg\\\":\\\"Katonda yayagala ensi\\\",\\\"sw\\\":\\\"Mungu aliupenda ulimwengu\\\"}"}}]}'
        def opener(request, timeout):
            self.assertIn("Bearer test-key", request.headers.get("Authorization", ""))
            return Response()
        translator = OpenAITextTranslator(api_key="test-key", opener=opener)
        result = translator.translate("God loves the world", "en", ["lg", "sw"])
        self.assertIn("lg", result)
        self.assertIn("sw", result)

    def test_openai_transcriber_parses_text_and_detected_language(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"text":"Hello church","language":"english"}'
        seen = {}
        def opener(request, timeout):
            seen["headers"] = request.headers
            seen["body"] = request.data
            return Response()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.wav"
            path.write_bytes(b"RIFF-test-audio")
            transcript = OpenAIWhisperTranscriber(api_key="test", opener=opener).transcribe(path)
            self.assertEqual(transcript.text, "Hello church")
            self.assertEqual(transcript.language, "en")
            self.assertIn(b"verbose_json", seen["body"])
            self.assertIn(b"sample.wav", seen["body"])

    def test_openai_provider_requires_key(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.wav"
            path.write_bytes(b"audio")
            with self.assertRaises(RuntimeError):
                OpenAIWhisperTranscriber(api_key="").transcribe(path)


class FinanceTests(unittest.TestCase):
    def test_finance_records_income_expense_and_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            db = MinistryDatabase(Path(folder) / "ministry.sqlite")
            income = db.record_transaction("income", "Offering", "1500.50", "USD", "treasurer")
            db.record_transaction("expense", "Transport", "250.25", "USD", "treasurer")
            summary = db.financial_summary("USD")
            self.assertEqual(summary["income_minor"], 150050)
            self.assertEqual(summary["expense_minor"], 25025)
            self.assertEqual(summary["balance_minor"], 125025)
            with db.session() as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM finance_audit WHERE transaction_id=?",
                                              (income,)).fetchone()[0], 1)

    def test_zero_decimal_currencies_reject_fractional_units(self):
        with tempfile.TemporaryDirectory() as folder:
            db = MinistryDatabase(Path(folder) / "ministry.sqlite")
            with self.assertRaises(ValueError):
                db.record_transaction("income", "Offering", "100.50", "UGX", "treasurer")
            db.record_transaction("income", "Offering", "100", "UGX", "treasurer")

    def test_members_departments_attendance_and_events(self):
        with tempfile.TemporaryDirectory() as folder:
            db = MinistryDatabase(Path(folder) / "ministry.sqlite")
            member = db.add_member("Amina", "M-001")
            department = db.add_department("Choir")
            db.assign_member(member, department, "leader")
            db.record_attendance("Amina", "Sunday service", member)
            db.add_event("Youth conference", "2026-12-20T09:00:00Z")
            with db.session() as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM member_departments").fetchone()[0], 1)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM attendance").fetchone()[0], 1)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM events").fetchone()[0], 1)

    def test_amount_validation(self):
        with self.assertRaises(ValueError):
            MinistryDatabase.amount_to_minor("-2")
        with self.assertRaises(ValueError):
            MinistryDatabase.amount_to_minor("1.234")


if __name__ == "__main__":
    unittest.main()
