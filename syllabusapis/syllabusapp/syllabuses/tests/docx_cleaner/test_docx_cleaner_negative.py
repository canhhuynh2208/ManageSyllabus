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
    def test_total_stripped_zero_when_empty(self):
        from handlers.docx_cleaner import CleanReport
        self.assertEqual(CleanReport().total_stripped, 0)



class TestDocxCleanerService_ValidateInput(TestCase):
    """Kiểm thử các trường hợp input không hợp lệ."""
    def test_raise_bad_zip_on_invalid_bytes(self):
        from handlers.docx_cleaner import DocxCleanerService
        with self.assertRaises(zipfile.BadZipFile):
            DocxCleanerService.clean(b'not a zip file')

    def test_raise_value_error_when_no_document_xml(self):
        from handlers.docx_cleaner import DocxCleanerService
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('word/styles.xml', '<styles/>')
        with self.assertRaises(ValueError) as ctx:
            DocxCleanerService.clean(buf.getvalue())
        self.assertIn('document.xml', str(ctx.exception))



class TestDocxCleanerService_CleanFile(TestCase):
    """Kiểm thử logic làm sạch trên file DOCX tối giản."""
    def test_clean_already_clean_file_returns_zero_report(self):
        """File không có direct formatting → report total = 0."""
        from handlers.docx_cleaner import DocxCleanerService
        body = (
            '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '  <w:pPr><w:pStyle w:val="Normal"/></w:pPr>'
            '  <w:r><w:t>Clean</w:t></w:r>'
            '</w:p>'
        )
        _, report = DocxCleanerService.clean(_build_minimal_docx(body))
        self.assertEqual(report.total_stripped, 0)
        self.assertEqual(report.empty_rpr_removed, 0)


