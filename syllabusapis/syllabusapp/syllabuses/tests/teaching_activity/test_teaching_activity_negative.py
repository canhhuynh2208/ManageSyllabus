from django.test import TestCase
from django.db import IntegrityError
from rest_framework import status
from rest_framework.test import APIClient

from syllabuses.models import (
    TeachingActivityType,
    TeachingSession,
    TeachingSessionActivity,
    ScheduleGroup,
    Syllabus,
    Subject,
    User,
    Lecturer,
    Faculty,
    Credit,
    TemplateSyllabus,
)
from handlers.renderers.complex.schedule_renderer import ScheduleSubRenderer


class TestTeachingActivityNegative(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="testuser_neg", password="password")
        self.lecturer = Lecturer.objects.create(user=self.user)
        self.faculty = Faculty.objects.create(name="CNTT_NEG")
        self.credit = Credit.objects.create(
            number_theory=2, number_practice=1, hour_self_study=60
        )
        self.subject = Subject.objects.create(
            code="IT002_NEG",
            name="Lập trình hướng đối tượng",
            credit=self.credit,
        )
        self.template = TemplateSyllabus.objects.create(
            name="Template Test NEG", version="v1.0"
        )
        self.syllabus = Syllabus.objects.create(
            name="Đề cương Test NEG",
            subject=self.subject,
            faculty=self.faculty,
            lecturer=self.lecturer,
            template=self.template,
        )
        self.schedule_group = ScheduleGroup.objects.create(name="Lý thuyết")

    def test_activity_type_read_only_post_disallowed(self):
        response = self.client.post(
            "/teaching-activity-types/",
            {"code": "hybrid", "name": "Học kết hợp", "position": 4},
        )
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_activity_type_read_only_delete_disallowed(self):
        act_type, _ = TeachingActivityType.objects.get_or_create(
            code="exam_neg", defaults={"name": "Thi cử", "position": 5, "is_active": True}
        )
        response = self.client.delete(f"/teaching-activity-types/{act_type.id}/")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_session_activity_missing_required_type_raises_error(self):
        session = TeachingSession.objects.create(
            syllabus=self.syllabus,
            schedule_group=self.schedule_group,
            session_no=1,
            content="Nội dung",
        )
        with self.assertRaises(IntegrityError):
            TeachingSessionActivity.objects.create(
                teaching_session=session,
                activity_type=None,
                activity="Học bài",
                hours=2.0,
            )

    def test_schedule_sub_renderer_empty_activities_does_not_crash(self):
        item_data = {"session_no": 1, "content": "Rỗng", "session_activities": []}
        act, hrs = ScheduleSubRenderer._extract_activity_data(item_data, "offline")
        self.assertEqual(act, "")
        self.assertEqual(hrs, 0.0)
