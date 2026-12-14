import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

import src.app as app_module
from src.auth import add_teacher, authenticate_teacher


class RequestStub:
    def __init__(self, session):
        self.session = session


class TeacherAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.credentials_path = Path(self.temp_dir.name) / "teachers.json"
        self.environment = patch.dict(
            os.environ, {"TEACHERS_FILE": str(self.credentials_path)}
        )
        self.environment.start()
        add_teacher("Ms Teacher", "a-strong-teacher-password")

    def tearDown(self):
        self.environment.stop()
        self.temp_dir.cleanup()

    def test_password_hash_authenticates_teacher_without_storing_plaintext(self):
        self.assertEqual(
            authenticate_teacher("ms teacher", "a-strong-teacher-password"),
            "Ms Teacher",
        )
        self.assertIsNone(authenticate_teacher("Ms Teacher", "wrong password"))
        self.assertNotIn(
            "a-strong-teacher-password", self.credentials_path.read_text()
        )

    def test_login_and_logout_manage_teacher_session(self):
        request = RequestStub({})
        result = app_module.login(
            app_module.TeacherLogin(
                username="ms teacher", password="a-strong-teacher-password"
            ),
            request,
        )

        self.assertEqual(result["username"], "Ms Teacher")
        self.assertEqual(request.session["teacher_username"], "Ms Teacher")

        app_module.logout(request)
        self.assertEqual(request.session, {})

    def test_unauthenticated_registration_changes_are_rejected(self):
        activity = {
            "description": "Test",
            "schedule": "Today",
            "max_participants": 3,
            "participants": [],
        }
        with patch.dict(app_module.activities, {"Test Activity": activity}):
            with self.assertRaises(HTTPException) as signup_error:
                app_module.signup_for_activity(
                    "Test Activity", "student@example.edu", RequestStub({})
                )
            self.assertEqual(signup_error.exception.status_code, 401)
            self.assertEqual(activity["participants"], [])

            with self.assertRaises(HTTPException) as unregister_error:
                app_module.unregister_from_activity(
                    "Test Activity", "student@example.edu", RequestStub({})
                )
            self.assertEqual(unregister_error.exception.status_code, 401)

    def test_authenticated_teacher_can_register_and_unregister_students(self):
        activity = {
            "description": "Test",
            "schedule": "Today",
            "max_participants": 3,
            "participants": [],
        }
        request = RequestStub({"teacher_username": "Ms Teacher"})
        with patch.dict(app_module.activities, {"Test Activity": activity}):
            app_module.signup_for_activity(
                "Test Activity", "student@example.edu", request
            )
            self.assertEqual(
                activity["participants"], ["student@example.edu"]
            )

            app_module.unregister_from_activity(
                "Test Activity", "student@example.edu", request
            )
            self.assertEqual(activity["participants"], [])


if __name__ == "__main__":
    unittest.main()
