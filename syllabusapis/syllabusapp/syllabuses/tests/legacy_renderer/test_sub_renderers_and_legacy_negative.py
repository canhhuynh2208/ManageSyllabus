from docx import Document
from django.test import TestCase

from handlers.renderer import MasterTemplateRenderer, int_to_roman
from handlers.renderers.complex.objective_renderer import ObjectiveSubRenderer
from handlers.renderers.simple.credit_renderer import CreditSubRenderer
from handlers.renderers.simple.lecturer_renderer import LecturerSubRenderer
from handlers.table_renderer import render_dynamic_tables


class SubRenderersAndLegacyNegativeTestCase(TestCase):
    """Kiểm thử negative & edge cho Objective/Lecturer/Credit SubRenderer và Legacy Renderers."""

    def test_sub_renderers_reject_non_matching_or_invalid_inputs(self):
        obj_r = ObjectiveSubRenderer()
        lec_r = LecturerSubRenderer()
        crd_r = CreditSubRenderer()

        self.assertFalse(obj_r.can_render("not-a-dict"))
        self.assertFalse(obj_r.can_render({"code": "credit"}))
        self.assertFalse(lec_r.can_render({"type": "text", "code": "lecturer_info"}))
        self.assertFalse(crd_r.can_render({"type": "text", "code": "credit"}))

        doc = Document()
        obj_r.render(doc, {"code": "objective_outcomes", "reference_data": []}, {})
        self.assertEqual(len(doc.tables), 1)
        self.assertEqual(len(doc.tables[0].rows), 1)

        doc2 = Document()
        lec_r.render(doc2, {"code": "lecturer_info", "reference_data": None}, {})
        crd_r.render(doc2, {"code": "credit", "reference_data": None}, {})
        self.assertEqual(len(doc2.tables), 0)
        self.assertEqual(len(doc2.paragraphs), 0)

    def test_credit_sub_renderer_handles_null_numeric_values(self):
        doc = Document()
        CreditSubRenderer().render(
            doc,
            {
                "type": "reference",
                "code": "credit",
                "reference_data": {"number_theory": None, "number_practice": 0, "hour_self_study": None},
            },
            {},
        )
        self.assertEqual([c.text for c in doc.tables[0].rows[1].cells], ["0", "0", "0", "0"])

    def test_render_dynamic_tables_handles_empty_list_and_non_template_table(self):
        doc = Document()
        tbl = doc.add_table(rows=2, cols=2)
        tbl.rows[0].cells[0].text = "Cột 1"
        tbl.rows[1].cells[0].text = "Dữ liệu tĩnh"

        render_dynamic_tables(doc, {"items": []})
        self.assertEqual(len(tbl.rows), 2)
        self.assertEqual(tbl.rows[1].cells[0].text, "Dữ liệu tĩnh")

    def test_int_to_roman_zero_and_missing_template_file(self):
        self.assertEqual(int_to_roman(0), "")
        tags = MasterTemplateRenderer.get_all_available_tags(template_id=999999)
        self.assertEqual(tags, {"SCALAR": [], "TABLE_FIXED": [], "TABLE_DYNAMIC": []})
        with self.assertRaises(FileNotFoundError):
            MasterTemplateRenderer("/nonexistent/path/template.docx")
