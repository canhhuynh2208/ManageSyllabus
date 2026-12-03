import copy
from docx import Document
from lxml import etree

from handlers.docx_renderer.block_processor import BlockProcessor
from handlers.docx_renderer.facade import ShellDocxRenderer
from handlers.docx_utils import wtag
from handlers.sample_data import build_sample_context
from syllabuses.models import Syllabus, TemplateBlock


class PreviewBuilder:
    """Build structured JSON preview cho 1 block in-memory."""

    @classmethod
    def build(
        cls,
        block: TemplateBlock,
        style_config: dict | None = None,
        syllabus: Syllabus | None = None,
        custom_columns: list[dict] | None = None,
        object_ids: list[str] | None = None,
        sub_position: int | None = None,
        with_context: bool = False,
        block_config: dict | None = None,
    ) -> dict:
        """Render một block trong bộ nhớ và trả về dữ liệu JSON preview."""
        if not block:
            return {
                "block_code": "",
                "block_name": "",
                "block_type": "text",
                "elements": [],
                "context": {"prev": None, "next": None},
            }

        if sub_position is None and block.template_id:
            sub_position = cls._resolve_sub_position(block)

        temp_block = cls._clone_block_with_style(block, style_config, block_config)
        data_context, sub_sections_map = cls._build_data_context(syllabus, block=temp_block)
        block_layout = dict(getattr(temp_block.template, "block_layout", {}) or {})
        if block_config and block_config.get("label_overrides"):
            tbl_code = (temp_block.config or {}).get("table_code") or (temp_block.config or {}).get("code") or temp_block.code.lower()
            overrides = dict(block_layout.get("label_overrides") or {})
            overrides[tbl_code] = block_config.get("label_overrides")
            block_layout["label_overrides"] = overrides

        doc = Document()
        BlockProcessor._render_block(
            doc,
            temp_block,
            data_context,
            block_layout,
            sub_sections_map,
            custom_columns=custom_columns,
            object_ids=object_ids,
            syllabus=syllabus,
            sub_position=sub_position,
        )

        elements = cls._serialize_body(doc._body._element)
        context_data = cls._resolve_context_blocks(block) if with_context else {"prev": None, "next": None}
        return {
            "block_code": temp_block.code,
            "code": (temp_block.config or {}).get("code") or temp_block.code,
            "block_name": temp_block.name,
            "block_type": temp_block.block_type,
            "elements": elements,
            "context": context_data,
        }

    @staticmethod
    def _resolve_context_blocks(block: TemplateBlock) -> dict:
        """Lookup prev/next sub-section trong cùng main_section."""
        if not block or not block.template_id:
            return {"prev": None, "next": None}

        from syllabuses.models import TemplateSubSection
        code = (block.config or {}).get("code") or block.code
        current_sub = TemplateSubSection.objects.filter(
            main_section__template_id=block.template_id,
            code=code,
        ).first()
        if not current_sub:
            current_sub = TemplateSubSection.objects.filter(
                main_section__template_id=block.template_id,
                name=block.name,
            ).first()

        if not current_sub:
            return {"prev": None, "next": None}

        ms = current_sub.main_section
        pos = current_sub.position
        prev_sub = TemplateSubSection.objects.filter(
            main_section=ms,
            position=pos - 1,
        ).first()
        next_sub = TemplateSubSection.objects.filter(
            main_section=ms,
            position=pos + 1,
        ).first()

        return {
            "prev": {"name": prev_sub.name, "position": prev_sub.position} if prev_sub else None,
            "next": {"name": next_sub.name, "position": next_sub.position} if next_sub else None,
        }

    @staticmethod
    def _resolve_sub_position(block: TemplateBlock) -> int | None:
        """Tìm số thứ tự vị trí của sub-section tương ứng với block."""
        if not block or not block.template_id:
            return None
        from syllabuses.models import TemplateSubSection
        code = (block.config or {}).get("code") or block.code
        sub = TemplateSubSection.objects.filter(
            main_section__template_id=block.template_id,
            code=code,
        ).first()
        if not sub:
            sub = TemplateSubSection.objects.filter(
                main_section__template_id=block.template_id,
                name=block.name,
            ).first()
        return sub.position if sub else block.position

    @staticmethod
    def _clone_block_with_style(
        block: TemplateBlock,
        style_config: dict | None,
        block_config: dict | None = None,
    ) -> TemplateBlock:
        """Tạo bản sao nông của block và ghi đè style hoặc config tạm."""
        temp = copy.copy(block)
        if style_config is not None:
            temp.style_config = style_config
        if block_config is not None:
            temp.config = {**(temp.config or {}), **block_config}
        return temp

    @classmethod
    def _build_data_context(
        cls,
        syllabus: Syllabus | None,
        block: TemplateBlock | None = None,
    ) -> tuple[dict, dict]:
        """Xây dựng data_context và sub_sections_map từ syllabus hoặc mẫu."""
        sample_ctx, sample_subs = build_sample_context([block] if block else None)
        if not syllabus:
            return sample_ctx, sample_subs

        data_ctx = {}
        try:
            from handlers.data_mapper import SyllabusDataMapper
            data_ctx = SyllabusDataMapper(syllabus).build()
        except Exception:
            data_ctx = {}
        renderer = ShellDocxRenderer()
        sub_sections_map = renderer._extract_sub_sections(syllabus)
        return {**sample_ctx, **data_ctx}, (sub_sections_map or sample_subs)

    @classmethod
    def _serialize_body(cls, body_elem: etree._Element) -> list[dict]:
        """Chuyển các phần tử đoạn văn và bảng trong body XML sang list."""
        elements = []
        for child in body_elem:
            tag = etree.QName(child.tag).localname
            if tag == "p":
                elements.append(cls._serialize_paragraph(child))
            elif tag == "tbl":
                elements.append(cls._serialize_table(child))
        return elements

    @classmethod
    def _serialize_paragraph(cls, p_elem: etree._Element) -> dict:
        """Tuần tự hóa phần tử w:p sang dict gồm căn lề, giãn dòng và runs."""
        pPr = p_elem.find(wtag("pPr"))
        alignment = cls._extract_alignment(pPr)
        line_spacing, space_before, space_after = cls._extract_spacing(pPr)

        runs = [cls._serialize_run(r) for r in p_elem.findall(wtag("r"))]
        full_text = "".join(r.get("text", "") for r in runs)
        if "ma trận tích hợp" in full_text.lower():
            alignment = "CENTER"
        return {
            "type": "paragraph",
            "alignment": alignment,
            "line_spacing": line_spacing,
            "space_before_pt": space_before,
            "space_after_pt": space_after,
            "runs": runs,
        }

    @staticmethod
    def _extract_alignment(pPr: etree._Element | None) -> str:
        """Trích xuất giá trị căn lề văn bản từ phần tử w:pPr."""
        if pPr is None:
            return "LEFT"
        jc = pPr.find(wtag("jc"))
        if jc is None:
            return "LEFT"
        val = jc.get(wtag("val"), "").lower()
        if val in {"both", "justify"}:
            return "JUSTIFY"
        if val == "center":
            return "CENTER"
        if val == "right":
            return "RIGHT"
        return "LEFT"

    @staticmethod
    def _extract_spacing(pPr: etree._Element | None) -> tuple[float, float, float]:
        """Extract spacing từ pPr. Fallback theo Word Normal mặc định (1.0, 0, 0)."""
        if pPr is None:
            return 1.0, 0.0, 0.0
        spacing = pPr.find(wtag("spacing"))
        if spacing is None:
            return 1.0, 0.0, 0.0

        line_val = spacing.get(wtag("line"))
        before_val = spacing.get(wtag("before"))
        after_val = spacing.get(wtag("after"))

        line = round(int(line_val) / 240, 2) if line_val and line_val.isdigit() else 1.0
        before = round(int(before_val) / 20, 1) if before_val and before_val.isdigit() else 0.0
        after = round(int(after_val) / 20, 1) if after_val and after_val.isdigit() else 0.0
        return line, before, after

    @classmethod
    def _serialize_run(cls, r_elem: etree._Element) -> dict:
        """Tuần tự hóa phần tử w:r sang dict chứa nội dung và style chữ."""
        parts = []
        for child in r_elem:
            local = etree.QName(child.tag).localname
            if local == "t":
                parts.append(child.text or "")
            elif local == "br":
                parts.append("\n")
        text = "".join(parts) if parts else "".join(t.text or "" for t in r_elem.findall(wtag("t")))
        rPr = r_elem.find(wtag("rPr"))
        if rPr is None:
            return {
                "text": text, "font_name": None, "font_size_pt": None,
                "bold": False, "italic": False, "underline": False, "color": None,
            }

        font_name = cls._extract_font(rPr)
        sz_el = rPr.find(wtag("sz"))
        font_size_pt = int(sz_el.get(wtag("val"))) / 2 if sz_el is not None and sz_el.get(wtag("val"), "").isdigit() else None

        bold = rPr.find(wtag("b")) is not None and rPr.find(wtag("b")).get(wtag("val")) not in {"0", "false"}
        italic = rPr.find(wtag("i")) is not None and rPr.find(wtag("i")).get(wtag("val")) not in {"0", "false"}
        underline = rPr.find(wtag("u")) is not None and rPr.find(wtag("u")).get(wtag("val")) not in {"none", "0"}

        color_el = rPr.find(wtag("color"))
        color = None
        if color_el is not None:
            val = color_el.get(wtag("val"))
            if val and val.lower() != "auto":
                color = f"#{val}"

        return {
            "text": text,
            "font_name": font_name,
            "font_size_pt": font_size_pt,
            "bold": bold,
            "italic": italic,
            "underline": underline,
            "color": color,
        }

    @staticmethod
    def _extract_font(rPr: etree._Element) -> str | None:
        """Trích xuất tên font ưu tiên từ phần tử w:rFonts trong w:rPr."""
        rFonts = rPr.find(wtag("rFonts"))
        if rFonts is None:
            return None
        return rFonts.get(wtag("ascii")) or rFonts.get(wtag("hAnsi")) or rFonts.get(wtag("cs"))

    @classmethod
    def _serialize_table(cls, tbl_elem: etree._Element) -> dict:
        """Tuần tự hóa phần tử w:tbl sang dict gồm các hàng, ô và cờ loại."""
        rows = []
        for idx, tr in enumerate(tbl_elem.findall(wtag("tr"))):
            is_header = idx == 0 or tr.find(f".//{{{W_NS}}}tblHeader") is not None
            is_header = idx == 0 or tr.find(f".//{wtag('tblHeader')}") is not None
            cells = [cls._serialize_cell(tc, is_header) for tc in tr.findall(wtag("tc"))]
            rows.append({"is_header": is_header, "cells": cells})
        cls._compute_rowspans(rows)
        first_cell_text = rows[0]["cells"][0].get("text", "") if rows and rows[0]["cells"] else ""
        is_legend = "không đáp ứng" in first_cell_text.lower()
        is_matrix = bool(
            rows
            and rows[0]["cells"]
            and "clos" in first_cell_text.strip().lower()
            and any("plo" in c.get("text", "").lower() for c in rows[0]["cells"][1:])
        )
        jc_el = tbl_elem.find(f".//{{{W_NS}}}tblPr/{{{W_NS}}}jc")
        jc_el = tbl_elem.find(f".//{wtag('tblPr')}/{wtag('jc')}")
        tbl_alignment = "CENTER" if (is_matrix or is_legend) else (jc_el.get(wtag("val"), "LEFT").upper() if jc_el is not None else "LEFT")
        return {
            "type": "table",
            "rows": rows,
            "borderless": is_legend,
            "is_legend": is_legend,
            "is_matrix": is_matrix,
            "alignment": tbl_alignment,
        }

    # [Kỹ thuật: Extract Method] Tách bước đếm số hàng gộp dọc của 1 ô giúp
    # _compute_rowspans giảm từ 3 cấp for lồng nhau xuống còn 2 cấp rõ ràng.
    @staticmethod
    def _measure_vertical_span(rows: list[dict], start_row_idx: int, start_col: int) -> int:
        """Đếm số hàng liên tiếp phía dưới tiếp nối vMerge tại cùng cột lưới."""
        span = 1
        for next_row in rows[start_row_idx + 1:]:
            match = next((c for c in next_row["cells"] if c.get("_grid_col") == start_col), None)
            if not match or not match.get("v_merge_continue"):
                break
            span += 1
        return span

    @classmethod
    def _compute_rowspans(cls, rows: list[dict]) -> None:
        """Tính toán rowspan và vị trí cột lưới cho các ô gộp dọc."""
        if not rows:
            return
        for r in rows:
            col_pos = 0
            for cell in r["cells"]:
                cell["_grid_col"] = col_pos
                col_pos += cell.get("colspan", 1)
        for i, row in enumerate(rows):
            for cell in row["cells"]:
                if cell.get("v_merge_continue"):
                    continue
                cell["rowspan"] = cls._measure_vertical_span(rows, i, cell["_grid_col"])
        for r in rows:
            for cell in r["cells"]:
                cell["grid_col"] = cell.pop("_grid_col", 0)

    @classmethod
    def _serialize_cell(cls, tc_elem: etree._Element, is_header: bool) -> dict:
        """Tuần tự hóa ô bảng w:tc gồm đoạn văn, nền, bảng lồng và gộp ô."""
        paragraphs = [cls._serialize_paragraph(p) for p in tc_elem.findall(wtag("p"))]
        text = "\n".join(
            "".join(r["text"] for r in p["runs"])
            for p in paragraphs
        ).strip()

        first_run = paragraphs[0]["runs"][0] if paragraphs and paragraphs[0]["runs"] else {}
        alignment = paragraphs[0]["alignment"] if paragraphs else "LEFT"

        shd = tc_elem.find(f".//{{{W_NS}}}shd")
        shd = tc_elem.find(f".//{wtag('shd')}")
        fill = shd.get(wtag("fill")) if shd is not None else None
        bg_color = f"#{fill}" if fill and fill.lower() not in {"auto", "none", "ffffff"} else None

        nested_tbl = tc_elem.find(wtag("tbl"))
        nested_table = cls._serialize_table(nested_tbl) if nested_tbl is not None else None

        tcPr = tc_elem.find(wtag("tcPr"))
        v_merge_continue = False
        colspan = 1
        if tcPr is not None:
            vmerge = tcPr.find(wtag("vMerge"))
            if vmerge is not None and vmerge.get(wtag("val"), "continue") != "restart":
                v_merge_continue = True
            grid_span = tcPr.find(wtag("gridSpan"))
            if grid_span is not None:
                span_val = grid_span.get(wtag("val"), "")
                if span_val.isdigit():
                    colspan = int(span_val)

        first_para = paragraphs[0] if paragraphs else {}
        return {
            "text": text,
            "paragraphs": paragraphs,
            "bold": first_run.get("bold", is_header),
            "italic": first_run.get("italic", False),
            "alignment": alignment,
            "font_name": first_run.get("font_name"),
            "font_size_pt": first_run.get("font_size_pt"),
            "color": first_run.get("color"),
            "bg_color": bg_color,
            "nested_table": nested_table,
            "rowspan": 1,
            "colspan": colspan,
            "v_merge_continue": v_merge_continue,
            "line_spacing": first_para.get("line_spacing"),
            "space_before_pt": first_para.get("space_before_pt"),
            "space_after_pt": first_para.get("space_after_pt"),
        }
