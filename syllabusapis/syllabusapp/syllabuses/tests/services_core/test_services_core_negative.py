from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase

from services.notify_service import NotifyService
from services.synchronize_service import TableSyncStrategy, TemplateSyncService
from services.user_service import UserService
from syllabuses.models import (
    TemplateMainSection,
    TemplateSyllabus,
    TemplateTableSubSection,
    User,
)


class CoreServicesNegativeTestCase(TestCase):
    """Kiểm thử negative & mock failure cho NotifyService, TemplateSyncService và UserService."""

    @patch("services.notify_service._redis_client")
    def test_notify_template_updated_swallows_redis_connection_error(self, mock_redis):
        mock_redis.publish.side_effect = ConnectionError("Redis unavailable")

        NotifyService.notify_template_updated(1, "Template 2025", {"k": "v"})

        mock_redis.publish.assert_called_once()

    @patch("services.synchronize_service.redis_client")
    def test_template_sync_handles_zero_linked_syllabuses(self, mock_redis):
        template = TemplateSyllabus.objects.create(name="T_Empty", version="v1.0", is_active=False)

        TemplateSyncService.sync(template)

        mock_redis.publish.assert_called_once()

    def test_table_sync_strategy_returns_empty_schema_when_missing_everywhere(self):
        template = TemplateSyllabus.objects.create(name="T_NoSchema", version="v1.0", is_active=False)
        tpl_main = TemplateMainSection.objects.create(
            template=template, name="M1", code="m1", position=1
        )
        tpl_tbl = TemplateTableSubSection.objects.create(
            main_section=tpl_main, name="T", code="no_schema_tbl", type="table", position=1, table_schema=None
        )

        schema = TableSyncStrategy()._get_template_schema(tpl_tbl)
        self.assertEqual(schema, {"columns": [], "rows": []})

    def test_register_user_rejects_invalid_username_and_weak_password(self):
        res_bad_user, code_bad_user = UserService.register_user(
            {"username": "bad@name!", "password": "StrongPassword123!"}
        )
        self.assertEqual(code_bad_user, 400)
        self.assertFalse(User.objects.filter(username="bad@name!").exists())

        res_weak_pw, code_weak_pw = UserService.register_user(
            {"username": "weak_pw_user", "password": "123"}
        )
        self.assertEqual(code_weak_pw, 400)
        self.assertFalse(User.objects.filter(username="weak_pw_user").exists())

    @patch("syllabuses.serializer.Lecturer.objects.create", side_effect=DatabaseError("DB fail"))
    def test_register_user_rolls_back_user_when_lecturer_creation_fails(self, _mock_create):
        result, status_code = UserService.register_user(
            {
                "username": "rollback_lec_01",
                "password": "StrongPassword123!",
                "email": "rb@ou.edu.vn",
            }
        )

        self.assertEqual(status_code, 400)
        self.assertFalse(User.objects.filter(username="rollback_lec_01").exists())
