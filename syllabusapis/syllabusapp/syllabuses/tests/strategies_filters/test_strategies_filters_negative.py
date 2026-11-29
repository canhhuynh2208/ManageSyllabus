from types import SimpleNamespace
from unittest.mock import MagicMock

from django.test import TestCase
from rest_framework.exceptions import ValidationError

from syllabuses.filters import FacultyFilter, SyllabusFilter, TemplateFilter
from syllabuses.models import (
    Faculty,
    MainSection,
    ReferenceSubSection,
    Syllabus,
    TemplateMainSection,
    TemplateSyllabus,
    TemplateTableSubSection,
    User,
)
from syllabuses.perms import IsAdmin, IsSpecialist
from syllabuses.strategies import ReferenceStrategy, SelectionStrategy, TableStrategy


class StrategiesPermsFiltersNegativeTestCase(TestCase):
    """Kiểm thử negative & edge cho Strategies, Permissions và Filters."""

    def setUp(self):
        self.template = TemplateSyllabus.objects.create(name="T_Neg", version="v1.0", is_active=False)
        self.tpl_main = TemplateMainSection.objects.create(
            template=self.template, name="M1", code="m1", position=1
        )
        self.regular_user = User.objects.create_user(
            username="reg_pf_neg", password="StrongPassword123!", user_role="user"
        )
        self.specialist_user = User.objects.create_user(
            username="spec_pf_neg", password="StrongPassword123!", user_role="specialist"
        )

    def test_selection_strategy_raises_validation_error_without_attribute_group(self):
        with self.assertRaises(ValidationError):
            SelectionStrategy().upsert_template(
                self.tpl_main,
                {"name": "Mục lỗi", "code": "sel_err", "position": 1, "type": "selection"},
                {},
                None,
            )

    def test_table_strategy_handles_invalid_json_string_schema(self):
        tpl_tbl = TemplateTableSubSection.objects.create(
            main_section=self.tpl_main,
            name="Bảng lỗi JSON",
            code="bad_json_tbl",
            type="table",
            position=1,
            table_schema="{invalid json",
        )
        schema = TableStrategy()._get_template_schema(tpl_tbl)
        self.assertEqual(schema, {"columns": [], "rows": []})

    def test_reference_strategy_ignores_unknown_code_and_none_reference_data(self):
        mock_serializer = MagicMock()
        mock_sub = MagicMock()
        mock_sub.code = "unknown_ref_code"
        mock_sub.referencesubsection = MagicMock()

        ReferenceStrategy().update_syllabus(mock_sub, {"reference_data": {}}, None, mock_serializer)
        mock_sub.referencesubsection.save.assert_called_once()

        mock_sub.referencesubsection.reset_mock()
        ReferenceStrategy().update_syllabus(mock_sub, {"reference_data": None}, None, mock_serializer)
        mock_sub.referencesubsection.save.assert_not_called()

    def test_permissions_deny_anonymous_and_wrong_roles(self):
        anon_req = SimpleNamespace(user=SimpleNamespace(is_authenticated=False))
        reg_req = SimpleNamespace(user=self.regular_user)
        spec_req = SimpleNamespace(user=self.specialist_user)

        self.assertFalse(IsSpecialist().has_permission(anon_req, None))
        self.assertFalse(IsSpecialist().has_permission(reg_req, None))
        self.assertFalse(IsAdmin().has_permission(anon_req, None))
        self.assertFalse(IsAdmin().has_permission(reg_req, None))
        self.assertFalse(IsAdmin().has_permission(spec_req, None))

    def test_filters_return_full_qs_on_empty_and_zero_on_non_matching_keyword(self):
        Faculty.objects.create(name="Khoa Hóa")
        qs_fac = Faculty.objects.all()
        self.assertEqual(FacultyFilter().custom_search(qs_fac, "q", "").count(), qs_fac.count())
        self.assertEqual(FacultyFilter().custom_search(qs_fac, "q", "khongtontai").count(), 0)
        self.assertEqual(
            TemplateFilter().custom_search(TemplateSyllabus.objects.all(), "q", "khongtontai").count(), 0
        )
        self.assertEqual(
            SyllabusFilter().custom_search(Syllabus.objects.all(), "q", "").count(),
            Syllabus.objects.count(),
        )
