import os
import io
import json
import zipfile
import re
import tempfile
import time
from datetime import timedelta
from unittest.mock import patch, MagicMock

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from django.db import DatabaseError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APIClient
from lxml import etree

from syllabuses.models import (
    Faculty, Lecturer, TemplateBlock, TemplateSyllabus, User,
    CustomColumn, CustomColumnValue, Syllabus, Subject, Credit,
    TemplateMainSection, TemplateSubSection,
    TypeAssessment, Assessment, Method, ScheduleGroup, TeachingSession,
    CourseObjective, CourseLearningOutcome, LearningMaterial,
    TypeLearningMaterial, SyllabusLearningMaterial,
    MainSection, SubSection, TextSubSection, SelectionSubSection, TableSubSection,
    SyllabusSignature,
)
from handlers.shell_renderer import ShellDocxRenderer, _to_roman, W_NS
from handlers.preview_builder import PreviewBuilder


from lxml import etree

def _build_minimal_docx(document_xml_body: str) -> bytes:
    """
    Helper: Tạo file DOCX tối giản trong bộ nhớ.
    Chỉ chứa word/document.xml với nội dung được truyền vào.
    Dùng để kiểm thử mà không cần file DOCX thật.
    """
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    full_xml = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W}">'
        f'<w:body>{document_xml_body}</w:body>'
        f'</w:document>'
    ).encode('utf-8')

    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as z:
        z.writestr('word/document.xml', full_xml)
        z.writestr('[Content_Types].xml', '<Types/>')
    return output.getvalue()

def _parse_document_xml_from_bytes(docx_bytes: bytes) -> etree._Element:
    """Helper: Đọc và parse word/document.xml từ DOCX BytesIO."""
    with zipfile.ZipFile(io.BytesIO(docx_bytes)) as z:
        return etree.fromstring(z.read('word/document.xml'))

_W_NS_TEST = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def _wt(name):
    return f'{{{_W_NS_TEST}}}{name}'



class TestCleanReport(TestCase):
    """Kiểm thử dataclass CleanReport."""
    def test_total_stripped_is_sum_of_all_counters(self):
        from handlers.docx_cleaner import CleanReport
        report = CleanReport(
            sz_stripped=5, sz_cs_stripped=3, lang_stripped=10,
            spacing_stripped=2, jc_stripped=4
        )
        self.assertEqual(report.total_stripped, 24)

    def test_summary_contains_all_fields(self):
        from handlers.docx_cleaner import CleanReport
        report = CleanReport(sz_stripped=3, lang_stripped=7)
        self.assertIn('sz=3', report.summary())
        self.assertIn('lang=7', report.summary())



class TestDocxCleanerService_CleanFile(TestCase):
    """Kiểm thử logic làm sạch trên file DOCX tối giản."""
    def test_strips_sz_szcs_lang_from_rpr(self):
        """sz, szCs, lang phải bị xóa khỏi w:rPr."""
        from handlers.docx_cleaner import DocxCleanerService
        body = (
            '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '  <w:r>'
            '    <w:rPr>'
            '      <w:sz w:val="26"/>'
            '      <w:szCs w:val="26"/>'
            '      <w:lang w:val="nl-NL"/>'
            '    </w:rPr>'
            '    <w:t>Hello</w:t>'
            '  </w:r>'
            '</w:p>'
        )
        cleaned_buf, report = DocxCleanerService.clean(_build_minimal_docx(body))
        root = _parse_document_xml_from_bytes(cleaned_buf.read())

        self.assertEqual(len(list(root.iter(_wt('rPr')))), 0)
        self.assertEqual(report.sz_stripped, 1)
        self.assertEqual(report.sz_cs_stripped, 1)
        self.assertEqual(report.lang_stripped, 1)
        self.assertEqual(report.empty_rpr_removed, 1)

    def test_strips_spacing_and_jc_from_ppr(self):
        """spacing và jc phải bị xóa khỏi w:pPr."""
        from handlers.docx_cleaner import DocxCleanerService
        body = (
            '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '  <w:pPr>'
            '    <w:spacing w:line="360" w:lineRule="auto"/>'
            '    <w:jc w:val="both"/>'
            '  </w:pPr>'
            '  <w:r><w:t>Content</w:t></w:r>'
            '</w:p>'
        )
        cleaned_buf, report = DocxCleanerService.clean(_build_minimal_docx(body))
        root = _parse_document_xml_from_bytes(cleaned_buf.read())
        pPr = root.find('.//' + _wt('pPr'))

        self.assertIsNotNone(pPr)
        self.assertIsNone(pPr.find(_wt('spacing')))
        self.assertIsNone(pPr.find(_wt('jc')))
        self.assertEqual(report.spacing_stripped, 1)
        self.assertEqual(report.jc_stripped, 1)

    def test_preserves_bold_italic_color_in_rpr(self):
        """b, i, color PHẢI được giữ nguyên — đây là whitelist."""
        from handlers.docx_cleaner import DocxCleanerService
        body = (
            '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '  <w:r>'
            '    <w:rPr>'
            '      <w:b/>'
            '      <w:i/>'
            '      <w:color w:val="FF0000"/>'
            '      <w:sz w:val="26"/>'
            '    </w:rPr>'
            '    <w:t>Important</w:t>'
            '  </w:r>'
            '</w:p>'
        )
        cleaned_buf, report = DocxCleanerService.clean(_build_minimal_docx(body))
        root = _parse_document_xml_from_bytes(cleaned_buf.read())
        rPr = root.find('.//' + _wt('rPr'))

        self.assertIsNotNone(rPr, "rPr bị xóa nhầm — vẫn còn b/i/color")
        self.assertIsNotNone(rPr.find(_wt('b')),     "b (bold) bị strip nhầm!")
        self.assertIsNotNone(rPr.find(_wt('i')),     "i (italic) bị strip nhầm!")
        self.assertIsNotNone(rPr.find(_wt('color')), "color bị strip nhầm!")
        self.assertIsNone(rPr.find(_wt('sz')),       "sz phải bị strip")
        self.assertEqual(report.sz_stripped, 1)

    def test_preserves_numpr_in_ppr(self):
        """numPr (cấu trúc đánh số) PHẢI được giữ nguyên."""
        from handlers.docx_cleaner import DocxCleanerService
        body = (
            '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '  <w:pPr>'
            '    <w:pStyle w:val="ListParagraph"/>'
            '    <w:numPr>'
            '      <w:ilvl w:val="0"/>'
            '      <w:numId w:val="24"/>'
            '    </w:numPr>'
            '    <w:jc w:val="both"/>'
            '    <w:spacing w:line="360" w:lineRule="auto"/>'
            '  </w:pPr>'
            '  <w:r><w:t>I. Thong tin</w:t></w:r>'
            '</w:p>'
        )
        cleaned_buf, report = DocxCleanerService.clean(_build_minimal_docx(body))
        root = _parse_document_xml_from_bytes(cleaned_buf.read())
        pPr = root.find('.//' + _wt('pPr'))

        self.assertIsNotNone(pPr.find(_wt('numPr')),  "numPr bị strip nhầm!")
        self.assertIsNone(pPr.find(_wt('jc')),        "jc phải bị strip")
        self.assertIsNone(pPr.find(_wt('spacing')),   "spacing phải bị strip")
        self.assertEqual(report.jc_stripped, 1)
        self.assertEqual(report.spacing_stripped, 1)

    def test_preserves_gridspan_and_vmerge_in_table(self):
        """gridSpan và vMerge (ô bảng merge) PHẢI được giữ nguyên."""
        from handlers.docx_cleaner import DocxCleanerService
        body = (
            '<w:tbl xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '  <w:tr>'
            '    <w:tc>'
            '      <w:tcPr><w:gridSpan w:val="3"/></w:tcPr>'
            '      <w:p>'
            '        <w:pPr><w:jc w:val="center"/></w:pPr>'
            '        <w:r><w:rPr><w:sz w:val="26"/></w:rPr><w:t>Merged</w:t></w:r>'
            '      </w:p>'
            '    </w:tc>'
            '    <w:tc>'
            '      <w:tcPr><w:vMerge w:val="restart"/></w:tcPr>'
            '      <w:p><w:r><w:t>Cell</w:t></w:r></w:p>'
            '    </w:tc>'
            '  </w:tr>'
            '</w:tbl>'
        )
        cleaned_buf, report = DocxCleanerService.clean(_build_minimal_docx(body))
        root = _parse_document_xml_from_bytes(cleaned_buf.read())

        self.assertIsNotNone(root.find('.//' + _wt('gridSpan')), "gridSpan bị strip nhầm!")
        self.assertIsNotNone(root.find('.//' + _wt('vMerge')),   "vMerge bị strip nhầm!")
        self.assertEqual(report.sz_stripped, 1)
        self.assertEqual(report.jc_stripped, 1)

    def test_output_is_valid_zip_with_document_xml(self):
        """File đầu ra phải là ZIP hợp lệ chứa word/document.xml."""
        from handlers.docx_cleaner import DocxCleanerService
        body = '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'
        cleaned_buf, _ = DocxCleanerService.clean(_build_minimal_docx(body))
        with zipfile.ZipFile(cleaned_buf) as z:
            self.assertIn('word/document.xml', z.namelist())

    def test_clean_real_template_file(self):
        """Integration test: Chạy trên file template_master_final.docx thật."""
        import os
        from handlers.docx_cleaner import DocxCleanerService

        template_path = os.path.join(
            os.path.dirname(__file__),
            '..', 'media', 'templates', 'docx', 'template_master_final.docx'
        )
        if not os.path.exists(template_path):
            self.skipTest("File template_master_final.docx không tìm thấy")

        with open(template_path, 'rb') as f:
            file_bytes = f.read()

        cleaned_buf, report = DocxCleanerService.clean(file_bytes)

        self.assertGreater(report.total_stripped, 100)
        with zipfile.ZipFile(cleaned_buf) as z:
            self.assertIn('word/document.xml', z.namelist())
        self.assertGreater(report.sz_stripped, 0)
        self.assertGreater(report.lang_stripped, 0)


