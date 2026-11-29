import json
from unittest.mock import patch

from django.test import TestCase

from services.notify_service import NotifyService, TEMPLATE_STYLE_CHANNEL
from services.synchronize_service import (
    SelectionSyncStrategy,
    TableSyncStrategy,
    TemplateSyncService,
    TextSyncStrategy,
)
from services.user_service import UserService
from syllabuses.models import (
    AttributeGroup,
    Credit,
    Faculty,
    Lecturer,
    MainSection,
    SelectionSubSection,
    SubSection,
    Subject,
    Syllabus,
    TableSubSection,
    TemplateBlock,
    TemplateMainSection,
    TemplateSelectionSubSection,
    TemplateSubSection,
    TemplateSyllabus,
    TemplateTableSubSection,
    TemplateTextSubSection,
    TextSubSection,
    User,
)


class NotifyServicePositiveTestCase(TestCase):
    """Kiểm thử positive cho NotifyService."""

    @patch("services.notify_service._redis_client")
    def test_notify_template_updated_publishes_expected_json(self, mock_redis):
        NotifyService.notify_template_updated(
            template_id=7,
            template_name="Template 2026",
            label_overrides={"credit": {"credit_total": "TC"}},
        )

        mock_redis.publish.assert_called_once()
        channel, raw_payload = mock_redis.publish.call_args[0]
        self.assertEqual(channel, TEMPLATE_STYLE_CHANNEL)
        payload = json.loads(raw_payload)
        self.assertEqual(payload["action"], "style_updated")
        self.assertEqual(payload["template_id"], 7)
        self.assertEqual(payload["template_name"], "Template 2026")
        self.assertEqual(payload["label_overrides"], {"credit": {"credit_total": "TC"}})
        self.assertIn("updated_at", payload)

    def test_build_style_updated_payload_omits_empty_label_overrides(self):
        payload = NotifyService._build_style_updated_payload(3, "T3", None)
        self.assertEqual(payload["template_id"], 3)
        self.assertNotIn("label_overrides", payload)


class TemplateSyncServicePositiveTestCase(TestCase):
    """Kiểm thử positive cho TemplateSyncService và các SyncStrategy."""

    def setUp(self):
        self.faculty = Faculty.objects.create(name="Khoa CNTT")
        self.user = User.objects.create_user(
            username="lec_sync_pos",
            password="ValidPassword123!",
            email="sync@ou.edu.vn",
            user_role="user",
        )
        self.lecturer = Lecturer.objects.create(user=self.user, faculty=self.faculty)
        self.credit = Credit.objects.create(number_theory=3, number_practice=1, hour_self_study=60)
        self.subject = Subject.objects.create(name="Mạng máy tính", code="NET201", credit=self.credit)
        self.template = TemplateSyllabus.objects.create(name="T_Sync", version="v1.0", is_active=False)
        self.tpl_main = TemplateMainSection.objects.create(
            template=self.template, name="Thông tin chung", code="general_info", position=1
        )
        self.syllabus = Syllabus.objects.create(
            name="Đề cương Mạng",
            subject=self.subject,
            faculty=self.faculty,
            lecturer=self.lecturer,
            template=self.template,
            revision=1,
        )
        self.syl_main = MainSection.objects.create(
            syllabus=self.syllabus, name="Cũ", code="general_info", position=1
        )

    @patch("services.synchronize_service.redis_client")
    def test_sync_updates_revision_sections_and_publishes_event(self, mock_redis):
        TemplateTextSubSection.objects.create(
            main_section=self.tpl_main,
            name="Mô tả mới",
            code="course_desc",
            type="text",
            position=1,
            display_mode="textarea",
            place_holder="Nhập mô tả",
        )
        MainSection.objects.create(
            syllabus=self.syllabus, name="Mục cũ cần xóa", code="obsolete_main", position=2
        )

        TemplateSyncService.sync(self.template)

        self.syllabus.refresh_from_db()
        self.assertEqual(self.syllabus.revision, 2)
        self.assertFalse(MainSection.objects.filter(syllabus=self.syllabus, code="obsolete_main").exists())
        self.assertTrue(TextSubSection.objects.filter(main_section=self.syl_main, code="course_desc").exists())
        mock_redis.publish.assert_called_once()
        channel, raw = mock_redis.publish.call_args[0]
        self.assertEqual(channel, "syllabus_sync_channel")
        self.assertEqual(json.loads(raw)["action"], "sync_completed")

    def test_text_sync_strategy_create_and_update_preserves_content(self):
        tpl_text = TemplateTextSubSection.objects.create(
            main_section=self.tpl_main,
            name="Mục text",
            code="t_code",
            type="text",
            position=1,
            display_mode="readonly",
            place_holder="Placeholder 1",
        )
        strategy = TextSyncStrategy()
        tpl_base = TemplateSubSection.objects.get(id=tpl_text.id)
        created = strategy.create(self.syl_main, tpl_base)
        self.assertEqual(created.display_mode, "readonly")

        created.content = "Nội dung giảng viên đã nhập"
        created.save(update_fields=["content"])
        tpl_text.name = "Mục text đổi tên"
        tpl_text.display_mode = "textarea"
        tpl_text.save()

        sub_base = SubSection.objects.get(id=created.id)
        tpl_base = TemplateSubSection.objects.get(id=tpl_text.id)
        strategy.update(sub_base, tpl_base)
        created.refresh_from_db()
        self.assertEqual(created.name, "Mục text đổi tên")
        self.assertEqual(created.display_mode, "textarea")
        self.assertEqual(created.content, "Nội dung giảng viên đã nhập")

    def test_selection_sync_strategy_create_and_update(self):
        grp1 = AttributeGroup.objects.create(name="Nhóm 1")
        grp2 = AttributeGroup.objects.create(name="Nhóm 2")
        tpl_sel = TemplateSelectionSubSection.objects.create(
            main_section=self.tpl_main,
            name="Ngôn ngữ",
            code="lang_sel",
            type="selection",
            position=2,
            attribute_group_id=grp1.id,
        )
        strategy = SelectionSyncStrategy()
        tpl_base = TemplateSubSection.objects.get(id=tpl_sel.id)
        created = strategy.create(self.syl_main, tpl_base)
        self.assertEqual(created.attribute_group_id, grp1.id)

        tpl_sel.attribute_group_id = grp2.id
        tpl_sel.save()
        sub_base = SubSection.objects.get(id=created.id)
        tpl_base = TemplateSubSection.objects.get(id=tpl_sel.id)
        strategy.update(sub_base, tpl_base)
        created.refresh_from_db()
        self.assertEqual(created.attribute_group_id, grp2.id)

    def test_table_sync_strategy_create_and_schema_parsing(self):
        schema = {"columns": [{"id": "c_1", "headerName": "Cột 1"}], "rows": [{"id": "r_1", "c_1": ""}]}
        tpl_tbl = TemplateTableSubSection.objects.create(
            main_section=self.tpl_main,
            name="Bảng 1",
            code="custom_tbl_sync",
            type="table",
            position=3,
            table_schema=json.dumps(schema),
        )

        tpl_base = TemplateSubSection.objects.get(id=tpl_tbl.id)
        created = TableSyncStrategy().create(self.syl_main, tpl_base)
        self.assertIsInstance(created, TableSubSection)
        self.assertEqual(created.data["columns"][0]["headerName"], "Cột 1")


class UserServicePositiveTestCase(TestCase):
    """Kiểm thử positive cho UserService.register_user."""

    def test_register_user_creates_user_and_lecturer_profile(self):
        data = {
            "username": "new_lec_001",
            "password": "StrongPassword123!",
            "email": "new_lec_001@ou.edu.vn",
            "first_name": "Hùng",
            "last_name": "Võ",
        }

        result, status_code = UserService.register_user(data)

        self.assertEqual(status_code, 201)
        user = User.objects.get(username="new_lec_001")
        self.assertTrue(user.check_password("StrongPassword123!"))
        self.assertTrue(Lecturer.objects.filter(user=user).exists())
