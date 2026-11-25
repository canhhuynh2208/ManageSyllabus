"""
handlers/renderers/complex/schedule_renderer.py

Sub-Renderer xử lý Kế hoạch giảng dạy chi tiết theo ca học (Tables 9, 10, 11).
Phân biệt chính xác: "Lớp buổi sáng", "Lớp buổi tối", "Thực hành".
Hỗ trợ render động số cột hoạt động (5 + 2N cột) với header 4 tầng và tính tổng số giờ.
"""

import docx.text.paragraph
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from lxml import etree

from handlers.activity_utils import (
    build_schedule_activity_specs,
    extract_session_activity,
    resolve_template_schedule_activities,
)
from handlers.renderers.base_sub_renderer import BaseSubRenderer


class ScheduleSubRenderer(BaseSubRenderer):
    """Điền kế hoạch giảng dạy vào bảng tương ứng theo nhóm lịch học."""

    def can_render(self, sub_section: dict) -> bool:
        if not isinstance(sub_section, dict):
            return False
        code = (sub_section.get("code") or "").strip().lower()
        return code in {"teaching_schedule", "teaching_sessions"}

    @staticmethod
    def _resolve_activity_specs(sub_section: dict, context: dict | None = None) -> list[dict]:
        block_cfg = sub_section.get("_block_config")
        if not block_cfg and isinstance(context, dict):
            block_cfg = context.get("_schedule_block_config")
        template = context.get("_template") if isinstance(context, dict) else None
        raw_activities = resolve_template_schedule_activities(
            template=template,
            block_config=block_cfg,
        )
        return build_schedule_activity_specs(raw_activities)

    def render(self, doc: Document, sub_section: dict, context: dict) -> None:
        ref_data = sub_section.get("reference_data")
        if not ref_data or not isinstance(ref_data, list):
            return

        activity_specs = self._resolve_activity_specs(sub_section, context)
        expected_cols = 5 + 2 * len(activity_specs)
        flat_items = self._flatten_items(ref_data)
        grouped = self._group_by_schedule(flat_items)
        tables_map = self._map_schedule_tables(doc)

        for group_key, items in grouped.items():
            if not items:
                continue
            target_table = tables_map.get(group_key)
            target_table = self._ensure_compatible_table(
                doc, target_table, group_key, activity_specs, expected_cols
            )
            self._populate_schedule_table(target_table, items, activity_specs)
            self._apply_column_widths(target_table, activity_specs)

    @classmethod
    def _ensure_compatible_table(
        cls,
        doc: Document,
        target_table,
        group_key: str,
        activity_specs: list[dict],
        expected_cols: int,
    ):
        if not target_table:
            return cls._create_schedule_table(doc, group_key, activity_specs)
        if len(target_table.columns) >= 7 and len(target_table.columns) != expected_cols:
            return cls._replace_table_in_place(doc, target_table, activity_specs)
        if len(target_table.columns) == expected_cols:
            cls._sync_activity_headers(target_table, activity_specs)
        return target_table

    @classmethod
    def _replace_table_in_place(cls, doc: Document, old_table, activity_specs: list[dict]):
        total_cols = 5 + 2 * len(activity_specs)
        new_table = doc.add_table(rows=5, cols=total_cols)
        new_table.style = "Table Grid"
        cls._setup_header_rows(new_table, activity_specs)
        cls._setup_initial_total_row(new_table, len(activity_specs))
        old_tbl_el = old_table._tbl
        old_tbl_el.addprevious(new_table._tbl)
        old_tbl_el.getparent().remove(old_tbl_el)
        return new_table

    @staticmethod
    def _sync_activity_headers(table, activity_specs: list[dict]) -> None:
        if len(table.rows) < 2:
            return
        for idx, spec in enumerate(activity_specs):
            col_idx = 3 + 2 * idx
            if col_idx >= len(table.columns):
                continue
            table.cell(1, col_idx).text = spec["header_label"]

    @classmethod
    def _flatten_items(cls, items: list) -> list:
        flat = []
        for item in items:
            if not isinstance(item, dict):
                continue
            sessions = item.get("teaching_sessions")
            if not isinstance(sessions, list):
                flat.append(item)
                continue
            group_obj = item.get("schedule_group")
            for session in sessions:
                if not isinstance(session, dict):
                    continue
                copy_s = dict(session)
                if group_obj and "schedule_group" not in copy_s:
                    copy_s["schedule_group"] = group_obj
                flat.append(copy_s)
        return flat

    @staticmethod
    def _group_by_schedule(items: list) -> dict:
        grouped = {"morning": [], "evening": [], "practice": []}
        for item in items:
            g_obj = item.get("schedule_group") or {}
            g_name = g_obj.get("name", "").lower() if isinstance(g_obj, dict) else ""
            if "thực hành" in g_name or "practice" in g_name:
                grouped["practice"].append(item)
            elif "chiều" in g_name or "tối" in g_name or "evening" in g_name:
                grouped["evening"].append(item)
            else:
                grouped["morning"].append(item)
        return grouped

    @staticmethod
    def _map_schedule_tables(doc: Document) -> dict:
        mapping = {}
        for table in doc.tables:
            prev = table._element.getprevious()
            if prev is None or not prev.tag.endswith("p"):
                continue
            p_text = docx.text.paragraph.Paragraph(prev, doc).text.strip().lower()
            if "thực hành" in p_text:
                mapping["practice"] = table
            elif "buổi tối" in p_text or "buổi chiều" in p_text:
                mapping["evening"] = table
            elif "buổi sáng" in p_text:
                mapping["morning"] = table
        return mapping

    @staticmethod
    def _detect_header_count(table) -> int:
        for idx, row in enumerate(table.rows):
            cell_0_text = row.cells[0].text.strip() if row.cells else ""
            if cell_0_text == "(1)" or "(1)" in cell_0_text:
                return idx + 1
        return 1

    @staticmethod
    def _format_number(val) -> str:
        if val is None or val == 0:
            return ""
        try:
            num = float(val)
        except (ValueError, TypeError):
            return ""
        if num <= 0:
            return ""
        return str(int(num)) if num.is_integer() else str(num)

    @staticmethod
    def _format_clos_text(clos) -> str:
        if not clos:
            return ""
        if isinstance(clos, str):
            return clos
        parts = []
        for idx, c in enumerate(clos):
            if isinstance(c, dict):
                pos = c.get("position") or c.get("name") or c.get("id") or (idx + 1)
                parts.append(str(pos))
            elif isinstance(c, (int, str)):
                parts.append(str(c))
        return "\n".join(parts)

    @staticmethod
    def _format_assessments_text(assessments) -> str:
        if not assessments:
            return ""
        if isinstance(assessments, str):
            return assessments
        parts = []
        for a in assessments:
            if isinstance(a, dict):
                name = a.get("name") or a.get("code") or (f"A{a.get('id')}" if a.get("id") else "")
                if name:
                    parts.append(name.strip())
            elif isinstance(a, str):
                parts.append(a.strip())
        return "\n".join(parts)

    @staticmethod
    def _format_materials_text(materials) -> str:
        if not materials:
            return ""
        if isinstance(materials, str):
            return materials
        parts = []
        for idx, m in enumerate(materials):
            if isinstance(m, dict):
                name = m.get("order") or m.get("position") or (idx + 1)
                parts.append(f"[{name}]")
            elif isinstance(m, (int, str)):
                s = str(m).strip()
                parts.append(s if s.startswith("[") else f"[{s}]")
        return "".join(parts)

    @staticmethod
    def _extract_activity_data(
        item: dict,
        activity_target,
        fallback_category: str = "",
    ) -> tuple[str, float]:
        return extract_session_activity(item, activity_target, fallback_category)

    @classmethod
    def _fill_session_row(
        cls,
        row,
        item: dict,
        activity_specs: list[dict] | None = None,
    ) -> list[float]:
        specs = activity_specs or build_schedule_activity_specs()
        expected_cols = 5 + 2 * len(specs)
        if len(row.cells) > 0:
            row.cells[0].text = str(item.get("session_no", 1))
        if len(row.cells) > 1:
            row.cells[1].text = (item.get("content") or "").strip()
        if len(row.cells) > 2:
            row.cells[2].text = cls._format_clos_text(item.get("course_learning_outcomes"))

        hours_list = [0.0] * len(specs)
        if len(row.cells) >= expected_cols:
            for idx, spec in enumerate(specs):
                target = spec["id"] if spec["id"] is not None else spec["category"]
                act_text, act_hrs = cls._extract_activity_data(item, target, spec["category"])
                row.cells[3 + 2 * idx].text = act_text
                row.cells[4 + 2 * idx].text = cls._format_number(act_hrs)
                hours_list[idx] = act_hrs
            assess_col = 3 + 2 * len(specs)
            row.cells[assess_col].text = cls._format_assessments_text(item.get("assessments"))
            row.cells[assess_col + 1].text = cls._format_materials_text(item.get("learning_materials"))

        cls._align_session_cells(row, len(specs))
        return hours_list

    @staticmethod
    def _resolve_session_col_alignment(col_idx: int, act_count: int):
        if col_idx in {0, 2}:
            return WD_ALIGN_PARAGRAPH.CENTER
        if col_idx == 1:
            return WD_ALIGN_PARAGRAPH.LEFT
        act_end = 3 + 2 * act_count
        if 3 <= col_idx < act_end:
            is_hours_col = (col_idx - 3) % 2 == 1
            return WD_ALIGN_PARAGRAPH.CENTER if is_hours_col else WD_ALIGN_PARAGRAPH.LEFT
        return WD_ALIGN_PARAGRAPH.CENTER

    @classmethod
    def _align_session_cells(cls, row, act_count: int = 3) -> None:
        for ci, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            align = cls._resolve_session_col_alignment(ci, act_count)
            for p in cell.paragraphs:
                p.alignment = align
                for run in p.runs:
                    run.font.size = Pt(9.5)

    @classmethod
    def _populate_schedule_table(
        cls,
        table,
        items: list,
        activity_specs: list[dict] | None = None,
    ) -> None:
        if not items:
            return
        specs = activity_specs or build_schedule_activity_specs()
        header_count = cls._detect_header_count(table)
        total_tr = cls._detach_total_row(table, header_count)

        while len(table.rows) > header_count:
            tr = table.rows[-1]._tr
            tr.getparent().remove(tr)

        totals = [0.0] * len(specs)
        for item in items:
            row = table.add_row()
            row_hours = cls._fill_session_row(row, item, specs)
            for idx, hrs in enumerate(row_hours):
                totals[idx] += hrs

        if total_tr is not None:
            table._tbl.append(total_tr)
            cls._update_total_row(table.rows[-1], totals)

    @staticmethod
    def _detach_total_row(table, header_count: int):
        if len(table.rows) <= header_count:
            return None
        last_cell = table.rows[-1].cells[0].text.strip().lower()
        if "tổng cộng" not in last_cell and "total" not in last_cell:
            return None
        total_tr = table.rows[-1]._tr
        total_tr.getparent().remove(total_tr)
        return total_tr

    @classmethod
    def _update_total_row(cls, row, totals: list[float]) -> None:
        for idx, total_val in enumerate(totals):
            col_idx = 4 + 2 * idx
            if col_idx < len(row.cells) and total_val > 0:
                row.cells[col_idx].text = cls._format_number(total_val)
        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size = Pt(9.5)
                    run.bold = True

    @classmethod
    def _create_schedule_table(
        cls,
        doc: Document,
        group_key: str,
        activity_specs: list[dict] | None = None,
    ):
        specs = activity_specs or build_schedule_activity_specs()
        titles = {
            "morning": "Lớp buổi sáng",
            "evening": "Lớp buổi tối",
            "practice": "Thực hành",
        }
        p = doc.add_paragraph()
        p.add_run(titles.get(group_key, "Lớp buổi sáng")).bold = True

        total_cols = 5 + 2 * len(specs)
        table = doc.add_table(rows=5, cols=total_cols)
        table.style = "Table Grid"
        cls._setup_header_rows(table, specs)
        cls._setup_initial_total_row(table, len(specs))
        cls._apply_column_widths(table, specs)
        return table

    @classmethod
    def _setup_initial_total_row(cls, table, act_count: int = 3) -> None:
        row_idx = 4
        table.cell(row_idx, 0).merge(table.cell(row_idx, 2))
        table.cell(row_idx, 0).text = "Tổng cộng/Total"
        for idx in range(act_count):
            table.cell(row_idx, 3 + 2 * idx).text = "x"
        table.cell(row_idx, 3 + 2 * act_count).text = "x"
        table.cell(row_idx, 4 + 2 * act_count).text = "x"
        for cell in table.rows[row_idx].cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size = Pt(9.5)
                    run.bold = True

    @classmethod
    def _setup_header_rows(cls, table, activity_specs: list[dict] | None = None) -> None:
        specs = activity_specs or build_schedule_activity_specs()
        cls._merge_header_cells(table, len(specs))
        cls._set_header_texts(table, specs)
        cls._style_header_cells(table)

    @staticmethod
    def _merge_header_cells(table, act_count: int = 3) -> None:
        assess_col = 3 + 2 * act_count
        mat_col = 4 + 2 * act_count
        table.cell(0, 0).merge(table.cell(2, 0))
        table.cell(0, 1).merge(table.cell(2, 1))
        table.cell(0, 2).merge(table.cell(2, 2))
        table.cell(0, assess_col).merge(table.cell(2, assess_col))
        table.cell(0, mat_col).merge(table.cell(2, mat_col))
        table.cell(0, 3).merge(table.cell(0, assess_col - 1))
        for idx in range(act_count):
            start_col = 3 + 2 * idx
            table.cell(1, start_col).merge(table.cell(1, start_col + 1))

    @staticmethod
    def _set_header_texts(table, activity_specs: list[dict]) -> None:
        act_count = len(activity_specs)
        assess_col = 3 + 2 * act_count
        mat_col = 4 + 2 * act_count
        table.cell(0, 0).text = "Tuần/buổi học\nWeek\nSection"
        table.cell(0, 1).text = "Nội dung\nContent"
        table.cell(0, 2).text = "CĐR môn học\nCLOs"
        table.cell(0, 3).text = "Hoạt động dạy và học/Teaching and learning"
        table.cell(0, assess_col).text = "Bài đánh giá\nStudent assessment"
        table.cell(0, mat_col).text = "Tài liệu chính và tài liệu tham khảo\nTextbooks and materials"

        r3_nums = ["(1)", "(2)", "(3)"]
        for idx, spec in enumerate(activity_specs):
            act_col = 3 + 2 * idx
            table.cell(1, act_col).text = spec["header_label"]
            table.cell(2, act_col).text = "Hoạt động\nActivity"
            table.cell(2, act_col + 1).text = "Số giờ\nPeriods"
            r3_nums.extend([f"({4 + idx})", ""])

        r3_nums.extend([f"({4 + act_count})", f"({5 + act_count})"])
        for col_idx, num in enumerate(r3_nums):
            table.cell(3, col_idx).text = num

    @staticmethod
    def _style_header_cells(table) -> None:
        w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        for r in range(4):
            trPr = table.rows[r]._tr.get_or_add_trPr()
            if trPr.find(f"{{{w_ns}}}tblHeader") is None:
                trPr.append(etree.Element(f"{{{w_ns}}}tblHeader"))
            for cell in table.rows[r].cells:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                for p in cell.paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for run in p.runs:
                        run.font.size = Pt(9.5)
                        if r < 3:
                            run.bold = True
                        else:
                            run.italic = True

    @staticmethod
    def _build_col_twips(activity_specs: list[dict]) -> list[int]:
        twips = [850, 2600, 900]
        for spec in activity_specs:
            act_w = 2000 if spec.get("category") == "offline" else 1800
            twips.extend([act_w, 650])
        twips.extend([1300, 1300])
        return twips

    @classmethod
    def _apply_column_widths(
        cls,
        table,
        activity_specs: list[dict] | None = None,
    ) -> None:
        specs = activity_specs or build_schedule_activity_specs()
        expected_cols = 5 + 2 * len(specs)
        if not getattr(table, "columns", None) or len(table.columns) != expected_cols:
            return
        w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        col_twips = cls._build_col_twips(specs)
        tbl_grid = table._tbl.find(f"{{{w_ns}}}tblGrid")
        if tbl_grid is None:
            tbl_grid = etree.Element(f"{{{w_ns}}}tblGrid")
            table._tbl.insert(0, tbl_grid)
        tbl_grid.clear()
        for w in col_twips:
            gc = etree.SubElement(tbl_grid, f"{{{w_ns}}}gridCol")
            gc.set(f"{{{w_ns}}}w", str(w))

        tbl_pr = table._tbl.tblPr
        tbl_w = tbl_pr.find(f"{{{w_ns}}}tblW")
        if tbl_w is None:
            tbl_w = etree.SubElement(tbl_pr, f"{{{w_ns}}}tblW")
        tbl_w.set(f"{{{w_ns}}}w", str(sum(col_twips)))
        tbl_w.set(f"{{{w_ns}}}type", "dxa")

        for row in table.rows:
            if len(row.cells) != expected_cols or len(set(row.cells)) != expected_cols:
                continue
            for idx, cell in enumerate(row.cells):
                tc_pr = cell._element.get_or_add_tcPr()
                tc_w = tc_pr.find(f"{{{w_ns}}}tcW")
                if tc_w is None:
                    tc_w = etree.SubElement(tc_pr, f"{{{w_ns}}}tcW")
                tc_w.set(f"{{{w_ns}}}w", str(col_twips[idx]))
                tc_w.set(f"{{{w_ns}}}type", "dxa")
