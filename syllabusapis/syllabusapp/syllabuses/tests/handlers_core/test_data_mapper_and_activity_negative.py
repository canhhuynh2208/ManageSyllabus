from django.test import TestCase

from handlers.activity_utils import (
    build_schedule_activity_specs,
    classify_activity_category,
    extract_session_activity,
    normalize_activity_types_config,
    resolve_template_schedule_activities,
)
from handlers.data_mapper import (
    SyllabusDataMapper,
    _build_data_context,
    _extract_assessments_sub,
    _extract_clos_sub,
    _extract_credit_sub,
    _extract_lecturer_sub,
    _extract_materials_sub,
    _extract_objectives_sub,
    _extract_reference_sub,
    _extract_requirement_sub,
    _extract_schedule_sub,
    _extract_selection_sub,
    _extract_text_sub,
    _format_schedule_assessments,
    _format_schedule_clos,
    _format_schedule_materials,
)


class DataMapperAndActivityNegativeTestCase(TestCase):
    """Kiểm thử negative & edge cho data_mapper.py và activity_utils.py."""

    def test_data_mapper_extractors_handle_invalid_types_and_empty_inputs(self):
        ctx = {}
        _extract_text_sub({"type": "selection", "code": "x", "content": "y"}, ctx)
        _extract_text_sub({"type": "text", "code": "   ", "content": None}, ctx)
        _extract_selection_sub({"type": "text", "code": "x"}, ctx)
        _extract_credit_sub(None, ctx)
        _extract_credit_sub(["bad"], ctx)
        _extract_lecturer_sub(None, ctx)
        _extract_requirement_sub({"not": "list"}, ctx)
        _extract_objectives_sub(None, ctx)
        _extract_clos_sub("bad", ctx)
        _extract_materials_sub(None, ctx)
        _extract_assessments_sub(None, ctx)
        _extract_schedule_sub("bad", ctx)
        _extract_reference_sub({"type": "reference", "code": "unknown_ref", "reference_data": {}}, ctx)
        self.assertEqual(ctx, {})

    def test_data_mapper_credit_and_lecturer_null_fields(self):
        ctx = {}
        _extract_credit_sub({"number_theory": None, "number_practice": None, "hour_self_study": None}, ctx)
        _extract_lecturer_sub({"first_name": "Nam", "last_name": ""}, ctx)
        self.assertEqual(ctx["CREDIT_TOTAL"], "0")
        self.assertEqual(ctx["LECTURER_NAME"], "Nam")

    def test_schedule_formatters_and_build_context_empty_or_invalid(self):
        self.assertEqual(_format_schedule_clos([]), "")
        self.assertEqual(_format_schedule_assessments(None), "")
        self.assertEqual(_format_schedule_materials([]), "")
        self.assertEqual(_build_data_context("not-a-dict"), {})
        self.assertEqual(_build_data_context({"main_sections": [{"no_subs": True}]})["SYLLABUS_NAME"], "")

        mapper = SyllabusDataMapper({})
        self.assertEqual(mapper._call_method_safely(lambda x: x), None)
        self.assertEqual(mapper.build()["SYLLABUS_NAME"], "")

    def test_activity_utils_negative_and_edge_cases(self):
        self.assertEqual(classify_activity_category("Hoạt động ngoại khóa", ""), "")
        self.assertEqual(normalize_activity_types_config(None), [])
        self.assertEqual(normalize_activity_types_config("bad"), [])
        self.assertEqual(normalize_activity_types_config([123, None, {"id": 1, "name": "   "}]), [])

        self.assertEqual(len(resolve_template_schedule_activities(None, None)), 3)
        self.assertEqual(len(resolve_template_schedule_activities(None, {"activity_types": []})), 3)
        self.assertEqual(len(build_schedule_activity_specs([])), 3)

        self.assertEqual(extract_session_activity(None, "Offline"), ("", 0.0))
        self.assertEqual(extract_session_activity({}, "Offline"), ("", 0.0))
        self.assertEqual(
            extract_session_activity({"session_activities": [{"name": "A", "content": "X", "hours": 1}]}, "B"),
            ("", 0.0),
        )
