import sys
import unittest
import httpx
import json
import ast
import re
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from openrouter.errors import OpenRouterError

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.GameDTOs.GameResultDTO import GameResultDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO
from DTOs.ModelDTOs.CourseAuthoringDTO import GenerateCourseDraftRequestDTO
from DTOs.ModelDTOs.GeneratedCourseDTO import GeneratedCourseDTO
from Enums.Verdict import Verdict
from Prompts.GameAPIContext import CAPRI_GAME_API_CONTEXT
from Prompts.CourseGenerationSystemPrompt import COURSE_GENERATION_SYSTEM_PROMPT
from Prompts.CourseRevisionSystemPrompt import COURSE_REVISION_SYSTEM_PROMPT
from Services import CapriAIService, CodeReviewAIService, CourseAuthoringAIService
from Services.CapriAIService import CapriAIRequestError
from Services.CourseAuthoringAIService import CourseAuthoringAIError
from Controllers.CourseAuthoringController import generate_course_draft_controller
from fastapi import HTTPException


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

    def test_openrouter_http_statuses_are_preserved_without_logging_secrets(self):
        for status in (401, 403, 429, 502):
            with self.subTest(status=status):
                request = httpx.Request("POST", "https://openrouter.ai/api/v1/responses")
                response = httpx.Response(status, request=request, text='{"error":"provider failed"}')
                provider_error = OpenRouterError("provider request failed", response)
                router = _FakeRouter(error=provider_error)
                with patch.object(CapriAIService, "OPENROUTER_KEY", "test-key"), patch.object(CapriAIService, "OpenRouter", return_value=router):
                    with self.assertRaises(CapriAIRequestError) as context:
                        CapriAIService.request_capri_text("rules", "input")
                self.assertEqual(context.exception.provider_status, status)
                self.assertFalse(context.exception.timed_out)

    def test_openrouter_timeout_is_marked_as_timeout(self):
        router = _FakeRouter(error=httpx.ReadTimeout("request timed out"))
        with patch.object(CapriAIService, "OPENROUTER_KEY", "test-key"), patch.object(CapriAIService, "OpenRouter", return_value=router):
            with self.assertRaises(CapriAIRequestError) as context:
                CapriAIService.request_capri_text("rules", "input")
        self.assertTrue(context.exception.timed_out)

    def test_provider_error_log_redacts_api_keys(self):
        secret = "sk-or-v1-testsecretvalue"
        request = httpx.Request("POST", "https://openrouter.ai/api/v1/responses")
        response = httpx.Response(502, request=request, text=f'{{"error":"{secret}"}}')
        router = _FakeRouter(error=OpenRouterError("upstream failure", response))
        with patch.object(CapriAIService, "OPENROUTER_KEY", "test-key"), patch.object(CapriAIService, "OpenRouter", return_value=router):
            with self.assertLogs("Services.CapriAIService", level="ERROR") as captured:
                with self.assertRaises(CapriAIRequestError):
                    CapriAIService.request_capri_text("rules", "input")
        self.assertNotIn(secret, "\n".join(captured.output))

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
        self.successful_game_result = GameResultDTO(
            is_success=True,
            status="Completed",
            output="done",
        )

    def test_pass_fail_and_uncertain_verdicts_are_validated(self):
        for verdict in ("PASS", "FAIL", "UNCERTAIN"):
            payload = f'{{"verdict":"{verdict}","explanation":"reviewed","violations":[]}}'
            with self.subTest(verdict=verdict), patch.object(CodeReviewAIService, "request_capri_text", return_value=payload):
                result = CodeReviewAIService.review_student_code(
                    "print(1)", self.context, None, self.successful_game_result
                )
                self.assertEqual(result.verdict, Verdict[verdict])

    def test_malformed_or_empty_response_returns_uncertain(self):
        for response in ("not json", ""):
            with self.subTest(response=response), patch.object(CodeReviewAIService, "request_capri_text", return_value=response):
                result = CodeReviewAIService.review_student_code(
                    "pass", self.context, None, self.successful_game_result
                )
                self.assertEqual(result.verdict, Verdict.UNCERTAIN)

    def test_successful_execution_is_sent_to_ai_for_semantic_review(self):
        payload = '{"verdict":"PASS","explanation":"ok","violations":[]}'
        with patch.object(CodeReviewAIService, "request_capri_text", return_value=payload) as request:
            result = CodeReviewAIService.review_student_code(
                "print('done')", self.context, None, self.successful_game_result
            )
        self.assertEqual(result.verdict, Verdict.PASS)
        self.assertIn('"status": "Completed"', request.call_args.kwargs["instructions"])

    def test_uncompleted_level_cannot_be_overridden_by_ai_pass(self):
        failed_game = GameResultDTO(is_success=True, status="Playing", output="partial")
        with patch.object(CodeReviewAIService, "request_capri_text") as request:
            result = CodeReviewAIService.review_student_code(
                "move('up')", self.context, None, failed_game, game_completion_required=True
            )
        self.assertEqual(result.verdict, Verdict.FAIL)
        request.assert_not_called()

    def test_python_bridge_error_is_not_sent_to_ai_as_success(self):
        bridge_error = GameResultDTO(
            is_success=False,
            status="ExecutionError",
            stderr="ValueError: invalid move",
            error_message="ValueError: invalid move",
        )
        with patch.object(CodeReviewAIService, "request_capri_text") as request:
            result = CodeReviewAIService.review_student_code(
                "move('bad')", self.context, None, bridge_error
            )
        self.assertEqual(result.verdict, Verdict.FAIL)
        request.assert_not_called()

    def test_missing_execution_data_returns_uncertain_without_ai_call(self):
        with patch.object(CodeReviewAIService, "request_capri_text") as request:
            result = CodeReviewAIService.review_student_code("pass", self.context, None, None)
        self.assertEqual(result.verdict, Verdict.UNCERTAIN)
        request.assert_not_called()

    def test_successful_plain_python_execution_is_reviewed_with_actual_result(self):
        execution = CodeExecutionResult(
            stdout="Город: Москва\nТемпература: 21\n",
            stderr="",
            exit_code=0,
            timed_out=False,
        )
        response = '{"verdict":"PASS","explanation":"Вывод соответствует условию","violations":[]}'
        with patch.object(CodeReviewAIService, "request_capri_text", return_value=response) as request:
            result = CodeReviewAIService.review_student_code(
                'print("Город:", "Москва")', self.context, execution, game_result=None
            )
        self.assertEqual(result.verdict, Verdict.PASS)
        self.assertIn("Город: Москва", request.call_args.kwargs["instructions"])
        self.assertEqual(request.call_args.kwargs["user_input"], 'print("Город:", "Москва")')

    def test_successful_plain_execution_with_empty_stdout_can_be_reviewed(self):
        execution = CodeExecutionResult(stdout="", stderr="", exit_code=0)
        response = '{"verdict":"UNCERTAIN","explanation":"Недостаточно данных","violations":[]}'
        with patch.object(CodeReviewAIService, "request_capri_text", return_value=response) as request:
            result = CodeReviewAIService.review_student_code("x = 1", self.context, execution)
        self.assertEqual(result.verdict, Verdict.UNCERTAIN)
        request.assert_called_once()

    def test_plain_python_errors_never_reach_ai_or_pass(self):
        for execution in (
            CodeExecutionResult(stdout="", stderr="SyntaxError: invalid syntax", exit_code=1),
            CodeExecutionResult(stdout="partial", stderr="RuntimeError: failed", exit_code=1),
            CodeExecutionResult(stdout="", stderr="", exit_code=None, timed_out=True, error_message="timeout"),
        ):
            with self.subTest(execution=execution), patch.object(CodeReviewAIService, "request_capri_text") as request:
                result = CodeReviewAIService.review_student_code("bad code", self.context, execution)
            self.assertEqual(result.verdict, Verdict.FAIL)
            request.assert_not_called()

    def test_ai_pass_is_overridden_when_game_engine_reports_failure(self):
        failed_game = GameResultDTO(is_success=False, status="Playing", output="")
        with patch.object(CodeReviewAIService, "request_capri_text") as request:
            result = CodeReviewAIService.review_student_code(
                "pass", self.context, None, failed_game
            )
        self.assertEqual(result.verdict, Verdict.FAIL)
        request.assert_not_called()

    def test_unknown_execution_status_returns_uncertain(self):
        unknown_result = GameResultDTO(is_success=True, status="unknown")
        with patch.object(CodeReviewAIService, "request_capri_text") as request:
            result = CodeReviewAIService.review_student_code(
                "pass", self.context, None, unknown_result
            )
        self.assertEqual(result.verdict, Verdict.UNCERTAIN)
        request.assert_not_called()

    def test_provider_error_is_not_misreported_as_pass(self):
        with patch.object(CodeReviewAIService, "request_capri_text", side_effect=CapriAIRequestError("offline")):
            with self.assertRaises(CapriAIRequestError):
                CodeReviewAIService.review_student_code(
                    "pass", self.context, None, self.successful_game_result
                )


class CourseAuthoringAIServiceTests(unittest.TestCase):
    def test_course_prompts_preserve_markdown_python_examples(self):
        for prompt in (COURSE_GENERATION_SYSTEM_PROMPT, COURSE_REVISION_SYSTEM_PROMPT):
            with self.subTest(prompt=prompt[:32]):
                self.assertIn("Markdown-блоком с языком `python`", prompt)
                self.assertIn("переносы строк и отступы", prompt)
                self.assertIn("starter_code", prompt)

    @staticmethod
    def ready_response(language="Python", difficulty=2):
        return (
            '{"status":"ready","message":"Draft ready","course":'
            '{"title":"Basics","description":"Learn programming basics",'
            f'"language":"{language}","difficulty":{difficulty},"lessons":['
            '{"title":"First","description":"Intro","learning_goal":"Understand basics","order":1,'
            '"lectures":[{"title":"Syntax","explanation":"A sufficiently detailed lesson explanation.","code_example":null,"order":1}],'
            '"tasks":[{"title":"Print","description":"Write a simple print statement.","instructions":"Print a greeting.","starter_code":"","order":1,"game_level":null,"game_level_is_required":false}]}]}}'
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

    def test_generate_and_revise_send_the_same_game_api_context(self):
        generation_request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        course = GeneratedCourseDTO.model_validate(
            json.loads(self.ready_response())["course"]
        )
        revision_request = CourseAuthoringAIService.ReviseCourseDraftRequestDTO(
            course=course,
            request="Clarify the first lesson",
            target_audience="Beginners",
        )
        response = self.ready_response()

        with patch.object(CourseAuthoringAIService, "request_capri_text", return_value=response) as mocked:
            CourseAuthoringAIService.generate_course_draft(generation_request)
            generation_context = json.loads(mocked.call_args.kwargs["user_input"])["game_api"]
            CourseAuthoringAIService.revise_course_draft(revision_request)
            revision_context = json.loads(mocked.call_args.kwargs["user_input"])["game_api"]

        self.assertEqual(generation_context, CAPRI_GAME_API_CONTEXT)
        self.assertEqual(revision_context, CAPRI_GAME_API_CONTEXT)

    def test_mock_generated_game_task_uses_available_api_and_has_a_clear_goal(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        payload = json.loads(self.ready_response())
        task = payload["course"]["lessons"][0]["tasks"][0]
        task["instructions"] = "Перемести игрока вправо до Exit."
        task["starter_code"] = 'move("right")'
        task["game_level_is_required"] = True
        task["game_level"] = {
            "width": 2,
            "height": 1,
            "entities": [
                {"Id": 1, "Type": "Player", "X": 0, "Y": 0},
                {"Id": 2, "Type": "Exit", "X": 1, "Y": 0},
            ],
            "mechanics": {
                "CollectItems": False,
                "ExitRequiresAllItems": False,
                "WallCollision": True,
            },
        }

        with patch.object(
            CourseAuthoringAIService,
            "request_capri_text",
            return_value=json.dumps(payload, ensure_ascii=False),
        ):
            result = CourseAuthoringAIService.generate_course_draft(request)

        generated_task = result.course.lessons[0].tasks[0]
        allowed = {item["name"] for item in CAPRI_GAME_API_CONTEXT["functions"]}
        calls = {
            node.func.id
            for node in ast.walk(ast.parse(generated_task.starter_code))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        self.assertTrue(generated_task.game_level_is_required)
        self.assertTrue(generated_task.game_level)
        self.assertTrue(calls <= allowed)
        self.assertIn("Exit", generated_task.instructions)

    def test_game_api_context_has_only_executable_bridge_commands(self):
        repository_root = BACKEND_DIR.parents[1]
        bridge_source = (repository_root / "PythonBridge" / "student_program.py").read_text(encoding="utf-8")
        engine_source = (repository_root / "CapriGameEngine" / "Core" / "Actions" / "GameCommandParser.cs").read_text(encoding="utf-8")
        exposed = set(re.findall(r'"(move|collect)"\s*:\s*\1', bridge_source))
        engine_commands = set(re.findall(r'case\s+"([a-z]+)"\s*:', engine_source))
        described = {item["name"] for item in CAPRI_GAME_API_CONTEXT["functions"]}

        self.assertEqual(exposed, {"move", "collect"})
        self.assertEqual(engine_commands, {"move", "collect"})
        self.assertEqual(described, exposed)
        move = next(item for item in CAPRI_GAME_API_CONTEXT["functions"] if item["name"] == "move")
        self.assertEqual(move["arguments"]["direction"], ["up", "down", "left", "right"])

    def test_generation_normalizes_nonsequential_numeric_orders_from_array_sequence(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=3,
        )
        payload = json.loads(self.ready_response(difficulty=2))
        first = payload["course"]["lessons"][0]
        second = deepcopy(first)
        third = deepcopy(first)
        first["title"], first["order"] = "Variables", 3
        second["title"], second["order"] = "Conditions", 1
        third["title"], third["order"] = "Loops", 1
        payload["course"]["lessons"] = [first, second, third]

        with patch.object(
            CourseAuthoringAIService,
            "request_capri_text",
            return_value=json.dumps(payload),
        ):
            result = CourseAuthoringAIService.generate_course_draft(request)

        self.assertEqual([lesson.order for lesson in result.course.lessons], [1, 2, 3])
        self.assertEqual(
            [lesson.title for lesson in result.course.lessons],
            ["Variables", "Conditions", "Loops"],
        )

    def test_generation_reports_requested_lesson_count_mismatch(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=3,
        )
        with patch.object(
            CourseAuthoringAIService,
            "request_capri_text",
            return_value=self.ready_response(difficulty=2),
        ):
            with self.assertRaises(CourseAuthoringAIError) as context:
                CourseAuthoringAIService.generate_course_draft(request)
        self.assertEqual(context.exception.stage, "lesson_count_check")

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

    def test_provider_502_and_429_are_reported_as_temporary_503(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        for provider_status in (429, 502):
            with self.subTest(provider_status=provider_status), patch.object(
                CourseAuthoringAIService,
                "request_capri_text",
                side_effect=CapriAIRequestError("provider failed", provider_status=provider_status),
            ):
                with self.assertRaises(CourseAuthoringAIError) as context:
                    CourseAuthoringAIService.generate_course_draft(request)
                self.assertEqual(context.exception.http_status, 503)
                self.assertEqual(context.exception.stage, "provider")

    def test_provider_401_and_403_remain_configuration_errors(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        for provider_status in (401, 403):
            with self.subTest(provider_status=provider_status), patch.object(
                CourseAuthoringAIService,
                "request_capri_text",
                side_effect=CapriAIRequestError("provider rejected request", provider_status=provider_status),
            ):
                with self.assertRaises(CourseAuthoringAIError) as context:
                    CourseAuthoringAIService.generate_course_draft(request)
                self.assertEqual(context.exception.http_status, 502)

    def test_timeout_is_reported_as_temporary_503(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        with patch.object(
            CourseAuthoringAIService,
            "request_capri_text",
            side_effect=CapriAIRequestError("timed out", timed_out=True),
        ):
            with self.assertRaises(CourseAuthoringAIError) as context:
                CourseAuthoringAIService.generate_course_draft(request)
        self.assertEqual(context.exception.http_status, 503)

    def test_controller_returns_503_for_temporary_provider_failure(self):
        request = GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        failure = CourseAuthoringAIError("temporary outage", http_status=503, stage="provider")
        with patch("Controllers.CourseAuthoringController.generate_course_draft", side_effect=failure):
            with self.assertRaises(HTTPException) as context:
                generate_course_draft_controller(request, None)
        self.assertEqual(context.exception.status_code, 503)

    def test_malformed_json_and_invalid_course_are_rejected_with_stage(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        for response, stage in (
            ("not-json", "json_extraction"),
            ('{"status":"ready","message":"Bad","course":{"title":"broken"}}', "pydantic_validation"),
        ):
            with self.subTest(stage=stage), patch.object(
                CourseAuthoringAIService, "request_capri_text", return_value=response
            ):
                with self.assertRaises(CourseAuthoringAIError) as context:
                    CourseAuthoringAIService.generate_course_draft(request)
                self.assertEqual(context.exception.stage, stage)

    def test_status_course_mismatch_logs_only_safe_shape_details(self):
        request = CourseAuthoringAIService.GenerateCourseDraftRequestDTO(
            request="Create a beginner Python course",
            language="Python",
            difficulty=2,
            target_audience="Beginners",
            lesson_count=1,
        )
        invalid_responses = (
            '{"status":"ready","message":"draft","course":null}',
            '{"status":"needs_clarification","message":"question","course":{"title":"unneeded"}}',
        )
        for response, expected in zip(invalid_responses, ("status=ready course_present=False", "status=needs_clarification course_present=True")):
            with self.subTest(expected=expected), patch.object(
                CourseAuthoringAIService, "request_capri_text", return_value=response
            ):
                with self.assertLogs("Services.CourseAuthoringAIService", level="ERROR") as captured:
                    with self.assertRaises(CourseAuthoringAIError):
                        CourseAuthoringAIService.generate_course_draft(request)
                self.assertTrue(any(expected in message for message in captured.output))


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
