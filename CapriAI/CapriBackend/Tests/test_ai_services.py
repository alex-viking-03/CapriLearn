import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO
from Enums.Verdict import Verdict
from Services import CapriAIService, CodeReviewAIService, CourseAuthoringAIService
from Services.CapriAIService import CapriAIRequestError
from Services.CourseAuthoringAIService import CourseAuthoringAIError


class CapriAIServiceTests(unittest.TestCase):
    def test_missing_key_fails_before_provider_creation(self):
        with patch.object(CapriAIService, "OPENROUTER_KEY", " "), patch.object(CapriAIService, "OpenRouter") as client:
            with self.assertRaises(CapriAIRequestError):
                CapriAIService.request_capri_text("rules", "input")
        client.assert_not_called()

    def test_completed_text_response_and_json_schema_are_returned(self):
        message = SimpleNamespace(type="message", content=[SimpleNamespace(type="output_text", text='{"ok":true}')])
        response = SimpleNamespace(status="completed", output=[message])
        client = _FakeRouter(response=response)
        with patch.object(CapriAIService, "OPENROUTER_KEY", "test-key"), patch.object(CapriAIService, "OpenRouter", return_value=client):
            result = CapriAIService.request_capri_text("rules", "input", {"type": "object"}, "test_schema")
        self.assertEqual(result, '{"ok":true}')
        self.assertEqual(client.sent["text"]["format"]["name"], "test_schema")

    def test_provider_failure_and_incomplete_response_are_normalized(self):
        for router in (_FakeRouter(error=OSError("private detail")), _FakeRouter(response=SimpleNamespace(status="failed", output=[]))):
            with patch.object(CapriAIService, "OPENROUTER_KEY", "test-key"), patch.object(CapriAIService, "OpenRouter", return_value=router):
                with self.assertRaises(CapriAIRequestError):
                    CapriAIService.request_capri_text("rules", "input")

    def test_empty_provider_message_returns_empty_text(self):
        response = SimpleNamespace(status="completed", output=[])
        with patch.object(CapriAIService, "OPENROUTER_KEY", "test-key"), patch.object(CapriAIService, "OpenRouter", return_value=_FakeRouter(response=response)):
            self.assertEqual(CapriAIService.request_capri_text("rules", "input"), "")


class CodeReviewAIServiceTests(unittest.TestCase):
    def setUp(self):
        self.context = CapriTaskContextDTO(
            task_id=1,
            task_title="Loops",
            task_description="Write a loop that prints the required values.",
            task_instructions="Print the values from one to three.",
            language="Python",
        )

    def test_pass_fail_and_uncertain_verdicts_are_validated(self):
        for verdict in ("PASS", "FAIL", "UNCERTAIN"):
            payload = f'{{"verdict":"{verdict}","explanation":"reviewed","violations":[]}}'
            with self.subTest(verdict=verdict), patch.object(CodeReviewAIService, "request_capri_text", return_value=payload):
                result = CodeReviewAIService.review_student_code("print(1)", self.context, None)
                self.assertEqual(result.verdict, Verdict[verdict])

    def test_malformed_or_empty_response_returns_uncertain(self):
        for response in ("not json", ""):
            with self.subTest(response=response), patch.object(CodeReviewAIService, "request_capri_text", return_value=response):
                result = CodeReviewAIService.review_student_code("pass", self.context, None)
                self.assertEqual(result.verdict, Verdict.UNCERTAIN)

    def test_provider_error_is_not_misreported_as_pass(self):
        with patch.object(CodeReviewAIService, "request_capri_text", side_effect=CapriAIRequestError("offline")):
            with self.assertRaises(CapriAIRequestError):
                CodeReviewAIService.review_student_code("pass", self.context, None)


class CourseAuthoringAIServiceTests(unittest.TestCase):
    @staticmethod
    def ready_response(language="Python", difficulty=2):
        return (
            '{"status":"ready","message":"Draft ready","course":'
            '{"title":"Basics","description":"Learn programming basics",'
            f'"language":"{language}","difficulty":{difficulty},"lessons":['
            '{"title":"First","description":"Intro","learning_goal":"Understand basics","order":1,'
            '"lectures":[{"title":"Syntax","explanation":"A sufficiently detailed lesson explanation.","code_example":null,"order":1}],'
            '"tasks":[{"title":"Print","description":"Write a simple print statement.","instructions":"Print a greeting.","starter_code":"","order":1,"game_level":null}]}]}}'
        )

    def test_generation_validates_result_against_requested_language_difficulty_and_count(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        with patch.object(CourseAuthoringAIService, "request_capri_text", return_value=self.ready_response()):
            result = CourseAuthoringAIService.generate_course_draft(request)
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.course.language.value, "Python")

    def test_invalid_ai_structure_is_reported_as_authoring_error(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        with patch.object(CourseAuthoringAIService, "request_capri_text", return_value='{"status":"ready","message":"missing course"}'):
            with self.assertRaises(CourseAuthoringAIError):
                CourseAuthoringAIService.generate_course_draft(request)


class _FakeRouter:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.sent = {}
        self.responses = self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def send(self, **kwargs):
        self.sent = kwargs
        if self.error:
            raise self.error
        return self.response


if __name__ == "__main__":
    unittest.main()
