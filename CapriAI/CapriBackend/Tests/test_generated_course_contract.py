import json
import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from DTOs.ModelDTOs.CourseAuthoringDTO import (
    CourseSubmissionRequestDTO,
    GenerateCourseDraftRequestDTO,
    ReviseCourseDraftRequestDTO,
)
from DTOs.ModelDTOs.GeneratedCourseDTO import GeneratedCourseDTO


def task(order: int, *, game_level=None, required: bool = False):
    return {
        "title": f"Task {order}",
        "description": "A detailed task description for validation.",
        "instructions": "Complete the requested exercise.",
        "starter_code": "",
        "order": order,
        "game_level": game_level,
        "game_level_is_required": required,
    }


def lesson(order: int, tasks):
    return {
        "title": f"Lesson {order}",
        "description": "Lesson description.",
        "learning_goal": "Understand the lesson topic.",
        "order": order,
        "lectures": [{
            "title": "Lecture",
            "explanation": "This explanation is long enough for strict validation.",
            "code_example": None,
            "order": 1,
        }],
        "tasks": tasks,
    }


def course(lessons, difficulty=3):
    return {
        "title": "Python course",
        "description": "A course description.",
        "language": "Python",
        "difficulty": difficulty,
        "lessons": lessons,
    }


class GeneratedCourseContractTests(unittest.TestCase):
    def setUp(self):
        self.level = {
            "width": 4,
            "height": 3,
            "entities": [
                {"Id": None, "Type": "Player", "X": 0, "Y": 0},
                {"Id": 2, "Type": "Exit", "X": 3, "Y": 2},
            ],
            "mechanics": {
                "CollectItems": False,
                "ExitRequiresAllItems": False,
                "WallCollision": True,
            },
        }

    def test_accepts_one_lesson_without_game_level(self):
        parsed = GeneratedCourseDTO.model_validate(
            course([lesson(1, [task(1)])])
        )
        self.assertIsNone(parsed.lessons[0].tasks[0].game_level)
        self.assertFalse(parsed.lessons[0].tasks[0].game_level_is_required)

    def test_accepts_multiple_lessons_with_lectures_and_tasks(self):
        parsed = GeneratedCourseDTO.model_validate(
            course([
                lesson(1, [task(1), task(2)]),
                lesson(2, [task(1)]),
            ])
        )
        self.assertEqual(len(parsed.lessons), 2)
        self.assertEqual(len(parsed.lessons[0].lectures), 1)
        self.assertEqual(len(parsed.lessons[0].tasks), 2)

    def test_accepts_required_game_level_and_pascal_case_entity_json(self):
        parsed = GeneratedCourseDTO.model_validate(
            course([lesson(1, [task(1, game_level=self.level, required=True)])])
        )
        entity = parsed.lessons[0].tasks[0].game_level.entities[0]
        self.assertIsNone(entity.id)
        self.assertEqual(entity.type.value, "Player")
        serialized = parsed.model_dump(mode="json", by_alias=True)
        entity_json = serialized["lessons"][0]["tasks"][0]["game_level"]["entities"][0]
        self.assertEqual(entity_json, {"Id": None, "Type": "Player", "X": 0, "Y": 0})

    def test_accepts_wpf_revise_and_submit_request_shapes(self):
        draft = course([lesson(1, [task(1, game_level=self.level, required=True)])])
        revise_json = json.dumps({
            "course": draft,
            "request": "Add another explanation",
            "target_audience": "Начинающие",
        }, ensure_ascii=False)
        revise = ReviseCourseDraftRequestDTO.model_validate_json(revise_json)
        self.assertEqual(revise.course.title, "Python course")

        submission = CourseSubmissionRequestDTO.model_validate_json(
            json.dumps({"course": draft})
        )
        self.assertEqual(submission.course.lessons[0].tasks[0].game_level.entities[1].id, 2)

    def test_generation_and_course_difficulty_are_limited_to_one_through_five(self):
        for invalid in (0, 6):
            with self.subTest(difficulty=invalid):
                with self.assertRaises(ValidationError):
                    GeneratedCourseDTO.model_validate(course([lesson(1, [task(1)])], invalid))
                with self.assertRaises(ValidationError):
                    GenerateCourseDraftRequestDTO.model_validate({
                        "request": "Create a course about Python",
                        "language": "Python",
                        "difficulty": invalid,
                        "target_audience": "Beginners",
                        "lesson_count": 1,
                    })

    def test_rejects_missing_required_flag_and_unmapped_properties(self):
        payload = course([lesson(1, [task(1)])])
        del payload["lessons"][0]["tasks"][0]["game_level_is_required"]
        with self.assertRaises(ValidationError):
            GeneratedCourseDTO.model_validate(payload)

        payload = course([lesson(1, [task(1)])])
        payload["stale_frontend_field"] = True
        with self.assertRaises(ValidationError):
            GeneratedCourseDTO.model_validate(payload)


if __name__ == "__main__":
    unittest.main()
