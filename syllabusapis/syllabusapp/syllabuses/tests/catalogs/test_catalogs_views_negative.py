from datetime import timedelta
from unittest.mock import patch

from django.test import RequestFactory, TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from syllabuses.models import (
    AttributeGroup,
    Credit,
    Faculty,
    Lecturer,
    Major,
    Subject,
    Syllabus,
    TemplateSyllabus,
    TrainingProgram,
    User,
)
from syllabuses.views import CustomOauth2TokenView


class AuthAndCatalogViewsNegativeTestCase(TestCase):
    """Kiểm thử negative & boundary cho Auth token, current_user, danh mục, syllabus và export."""

    def setUp(self):
        self.client = APIClient()
        self.factory = RequestFactory()
        self.admin = User.objects.create_superuser(
            username="admin_cat_neg",
            password="AdminPassword123!",
            email="admin_neg@ou.edu.vn",
            user_role="admin",
        )
        self.specialist = User.objects.create_user(
            username="spec_cat_neg",
            password="SpecPassword123!",
            email="spec_neg@ou.edu.vn",
            user_role="specialist",
            is_active=True,
        )
        self.lecturer_user = User.objects.create_user(
            username="lec_cat_neg",
            password="LecPassword123!",
            email="lec_neg@ou.edu.vn",
            user_role="user",
            is_active=True,
        )
        self.other_lecturer_user = User.objects.create_user(
            username="lec_other_neg",
            password="LecPassword123!",
            email="other_neg@ou.edu.vn",
            user_role="user",
            is_active=True,
        )
        self.faculty = Faculty.objects.create(name="Khoa Toán")
        self.lecturer = Lecturer.objects.create(user=self.lecturer_user, faculty=self.faculty)
        Lecturer.objects.create(user=self.other_lecturer_user, faculty=self.faculty)
        self.credit = Credit.objects.create(number_theory=2, number_practice=1, hour_self_study=45)
        self.subject = Subject.objects.create(name="Giải tích", code="MATH101", credit=self.credit)
        self.template = TemplateSyllabus.objects.create(name="T_Neg", version="v1.0", is_active=True)
        self.syllabus = Syllabus.objects.create(
            name="Đề cương Giải tích",
            subject=self.subject,
            faculty=self.faculty,
            lecturer=self.lecturer,
            template=self.template,
            status=Syllabus.Status.APPROVED,
            approved_by=self.admin,
        )

    def test_oauth_token_rejects_blank_short_username_and_empty_password(self):
        req_blank = self.factory.post(
            "/o/token/", {"grand_type": "password", "username": "   ", "password": "abc"}
        )
        self.assertEqual(CustomOauth2TokenView.as_view()(req_blank).status_code, 400)

        req_short = self.factory.post(
            "/o/token/", {"grand_type": "password", "username": "ab", "password": "abc"}
        )
        self.assertEqual(CustomOauth2TokenView.as_view()(req_short).status_code, 400)

        req_no_pass = self.factory.post(
            "/o/token/", {"grand_type": "password", "username": "validuser", "password": ""}
        )
        self.assertEqual(CustomOauth2TokenView.as_view()(req_no_pass).status_code, 400)

    def test_current_user_requires_authentication(self):
        res = self.client.get("/users/current-user/")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_catalog_write_endpoints_forbidden_for_non_admin(self):
        self.client.force_authenticate(user=self.lecturer_user)
        self.assertEqual(
            self.client.post("/faculties/", {"name": "Khoa X"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post("/subjects/", {"name": "Môn X", "code": "MX01"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post("/majors/", {"name": "Ngành X", "code": "NX01"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                "/programme-learning-outcomes/", {"name": "PLO99"}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_catalog_endpoints_require_authentication(self):
        for url in ["/faculties/", "/subjects/", "/lecturers/", "/programme-learning-outcomes/"]:
            self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_lecturer_endpoint_rejects_post_method(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.post("/lecturers/", {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_subject_and_major_validation_errors(self):
        self.client.force_authenticate(user=self.admin)
        bad_subj = self.client.post(
            "/subjects/",
            {
                "name": "Môn lỗi",
                "code": "bad code!",
                "credit": {"number_theory": 0, "number_practice": 0, "hour_self_study": 0},
            },
            format="json",
        )
        self.assertEqual(bad_subj.status_code, status.HTTP_400_BAD_REQUEST)

        bad_major = self.client.post(
            "/majors/",
            {"name": "Ngành lỗi", "code": "a", "faculty": {"id": 999999, "name": "None"}},
            format="json",
        )
        self.assertEqual(bad_major.status_code, status.HTTP_400_BAD_REQUEST)

    def test_training_program_syllabuses_not_found_and_empty(self):
        major = Major.objects.create(name="Toán ứng dụng", code="TUD", faculty=self.faculty)
        empty_prog = TrainingProgram.objects.create(name="TUD 2025", academic_year=2025, major=major)
        self.client.force_authenticate(user=self.admin)

        res_404 = self.client.get("/training-programs/999999/syllabuses/")
        self.assertEqual(res_404.status_code, status.HTTP_404_NOT_FOUND)

        res_empty = self.client.get(f"/training-programs/{empty_prog.id}/syllabuses/")
        self.assertEqual(res_empty.status_code, status.HTTP_200_OK)
        items = res_empty.data["results"] if isinstance(res_empty.data, dict) else res_empty.data
        self.assertEqual(items, [])

    def test_attribute_group_negative_cases(self):
        self.client.force_authenticate(user=self.lecturer_user)
        self.assertEqual(
            self.client.post("/attribute-groups/", {"name": "Blocked"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.specialist)
        self.assertEqual(
            self.client.post("/attribute-groups/", {"name": "   "}, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        group = AttributeGroup.objects.create(name="Ngôn ngữ test")
        self.assertEqual(
            self.client.post(
                f"/attribute-groups/{group.id}/values/", {"name_value": "  "}, format="json"
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.patch(
                f"/attribute-groups/{group.id}/values/999999/", {"name_value": "X"}, format="json"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_syllabus_update_blocked_when_approved_and_invalid_deadline(self):
        self.client.force_authenticate(user=self.lecturer_user)
        res_approved = self.client.patch(
            f"/syllabuses/{self.syllabus.id}/", {"name": "Cố sửa"}, format="json"
        )
        self.assertEqual(res_approved.status_code, status.HTTP_400_BAD_REQUEST)

        self.syllabus.status = Syllabus.Status.DRAFT
        self.syllabus.approved_by = None
        self.syllabus.save(update_fields=["status", "approved_by"])
        now = timezone.now()
        res_short_deadline = self.client.patch(
            f"/syllabuses/{self.syllabus.id}/",
            {
                "start_date_edition": now.isoformat(),
                "end_date_edition": (now + timedelta(days=1)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(res_short_deadline.status_code, status.HTTP_400_BAD_REQUEST)

    def test_syllabus_detail_actions_enforce_queryset_and_auth(self):
        self.assertEqual(
            self.client.get(f"/syllabuses/{self.syllabus.id}/clos/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.client.force_authenticate(user=self.other_lecturer_user)
        self.assertEqual(
            self.client.get(f"/syllabuses/{self.syllabus.id}/clos/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.get("/syllabuses/999999/assessments/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.get("/syllabuses/999999/learning-materials/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_control_fields_forbidden_for_lecturer_and_export_handles_errors(self):
        self.client.force_authenticate(user=self.lecturer_user)
        self.assertEqual(
            self.client.get(f"/templates/{self.template.id}/control-fields/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(self.client.get("/export-syllabus/999999/").status_code, 404)

        with patch("syllabuses.views.ExportSyllabusDocxView._render_docx", side_effect=RuntimeError("boom")):
            res_err = self.client.get(f"/export-syllabus/{self.syllabus.id}/")
            self.assertEqual(res_err.status_code, 500)
            self.assertIn("Đã xảy ra lỗi xuất file", res_err.content.decode("utf-8"))
