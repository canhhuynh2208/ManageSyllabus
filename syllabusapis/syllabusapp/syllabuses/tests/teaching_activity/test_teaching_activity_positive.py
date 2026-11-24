from django.test import TestCase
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


class TestTeachingActivityPositive(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="testuser_pos", password="password")
        self.lecturer = Lecturer.objects.create(user=self.user)
        self.faculty = Faculty.objects.create(name="CNTT_POS")
        self.credit = Credit.objects.create(
            number_theory=3, number_practice=0, hour_self_study=90
        )
        self.subject = Subject.objects.create(
            code="IT001_POS",
            name="Nhập môn lập trình",
            credit=self.credit,
        )
        self.template = TemplateSyllabus.objects.create(
            name="Template Test POS", version="v1.0"
        )
        self.syllabus = Syllabus.objects.create(
            name="Đề cương Test POS",
            subject=self.subject,
            faculty=self.faculty,
            lecturer=self.lecturer,
            template=self.template,
        )
        self.schedule_group = ScheduleGroup.objects.create(name="Lý thuyết")
        self.type_offline, _ = TeachingActivityType.objects.get_or_create(
            code="offline", defaults={"name": "Trực tiếp", "position": 1, "is_active": True}
        )
        self.type_online, _ = TeachingActivityType.objects.get_or_create(
            code="online", defaults={"name": "Trực tuyến", "position": 2, "is_active": True}
        )
        self.type_self, _ = TeachingActivityType.objects.get_or_create(
            code="self_study", defaults={"name": "Tự học", "position": 3, "is_active": True}
        )

    def test_list_activity_types(self):
        response = self.client.get("/teaching-activity-types/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        codes = [item["code"] for item in response.data]
        self.assertIn("offline", codes)
        self.assertIn("online", codes)
        self.assertIn("self_study", codes)

    def test_session_activity_creation_and_properties(self):
        session = TeachingSession.objects.create(
            syllabus=self.syllabus,
            schedule_group=self.schedule_group,
            session_no=1,
            content="Chương 1: Giới thiệu Python",
        )
        TeachingSessionActivity.objects.create(
            teaching_session=session,
            activity_type=self.type_offline,
            activity="Nghe giảng và thảo luận",
            hours=3.0,
        )
        TeachingSessionActivity.objects.create(
            teaching_session=session,
            activity_type=self.type_online,
            activity="Xem video bài giảng",
            hours=1.5,
        )
        TeachingSessionActivity.objects.create(
            teaching_session=session,
            activity_type=self.type_self,
            activity="Đọc slide và làm bài tập",
            hours=6.0,
        )

        self.assertEqual(session.offline_activity, "Nghe giảng và thảo luận")
        self.assertEqual(session.offline_hours, 3.0)
        self.assertEqual(session.online_activity, "Xem video bài giảng")
        self.assertEqual(session.online_hours, 1.5)
        self.assertEqual(session.self_study_activity, "Đọc slide và làm bài tập")
        self.assertEqual(session.self_study_hours, 6.0)

    def test_session_backward_compatibility_property_setters(self):
        session = TeachingSession.objects.create(
            syllabus=self.syllabus,
            schedule_group=self.schedule_group,
            session_no=2,
            content="Chương 2: Cú pháp cơ bản",
        )
        session.offline_activity = "Thực hành tại lớp"
        session.offline_hours = 2.0
        session.online_activity = "Làm quiz LMS"
        session.online_hours = 1.0
        session.self_study_activity = "Làm bài tập lớn"
        session.self_study_hours = 4.0
        session.save()

        self.assertEqual(session.session_activities.count(), 3)
        self.assertEqual(session.offline_activity, "Thực hành tại lớp")
        self.assertEqual(session.offline_hours, 2.0)
        self.assertEqual(session.online_activity, "Làm quiz LMS")
        self.assertEqual(session.online_hours, 1.0)
        self.assertEqual(session.self_study_activity, "Làm bài tập lớn")
        self.assertEqual(session.self_study_hours, 4.0)

    def test_schedule_sub_renderer_with_dynamic_activities(self):
        item_data = {
            "session_no": 1,
            "content": "Nội dung bài học",
            "session_activities": [
                {"type_code": "offline", "activity": "Hoạt động trực tiếp", "hours": 2.0},
                {"type_code": "online", "activity": "Hoạt động online", "hours": 1.0},
                {"type_code": "self_study", "activity": "Tự học ở nhà", "hours": 5.0},
            ]
        }
        off_act, off_hrs = ScheduleSubRenderer._extract_activity_data(item_data, "offline")
        self.assertEqual(off_act, "Hoạt động trực tiếp")
        self.assertEqual(off_hrs, 2.0)

        on_act, on_hrs = ScheduleSubRenderer._extract_activity_data(item_data, "online")
        self.assertEqual(on_act, "Hoạt động online")
        self.assertEqual(on_hrs, 1.0)

        self_act, self_hrs = ScheduleSubRenderer._extract_activity_data(item_data, "self_study")
        self.assertEqual(self_act, "Tự học ở nhà")
        self.assertEqual(self_hrs, 5.0)
