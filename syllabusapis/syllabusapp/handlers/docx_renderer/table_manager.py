import re
from lxml import etree
from handlers.docx_utils import wtag
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from handlers.activity_utils import (
    build_schedule_activity_specs,
    resolve_template_schedule_activities,
)
from syllabuses.models import Syllabus, CustomColumnValue

PRINTABLE_TABLE_WIDTH = Inches(6.48)
PRINTABLE_LANDSCAPE_TABLE_WIDTH = Inches(10.10)
COMPACT_COL_THRESHOLD = 12
ULTRA_COMPACT_COL_THRESHOLD = 14
NESTED_TABLES = {"course_learning_outcomes", "assessment_method"}
APPEND_ALL_TABLES = {"teaching_sessions", "teaching_schedule"}
CREDIT_NUMERIC_COLUMN_TYPES = {"int", "decimal", "float", "number"}


class TableManager:
    """Quản lý cấu trúc, merge và custom columns cho table."""

    PRINTABLE_TABLE_WIDTH = PRINTABLE_TABLE_WIDTH
    PRINTABLE_LANDSCAPE_TABLE_WIDTH = PRINTABLE_LANDSCAPE_TABLE_WIDTH

    @classmethod
    def _apply_custom_columns(
        cls,
        tables: list,
        custom_columns: list[dict],
        block,
        syllabus: Syllabus | None,
        object_ids: list[str] | None,
        target_table_index: int,
        table_code: str,
    ) -> None:
        """Điều phối chèn các cột tùy biến vào một hoặc toàn bộ bảng."""
        if table_code in APPEND_ALL_TABLES:
            block_cfg = getattr(block, "config", None)
            for tbl in tables:
                cls._append_custom_columns_to_tables(
                    [tbl], custom_columns, template_id=block.template_id,
                    syllabus=syllabus, object_ids=object_ids, target_table_index=0,
                    table_code=table_code, block_config=block_cfg,
                )
            return

        cls._append_custom_columns_to_tables(
            tables, custom_columns, template_id=block.template_id,
            syllabus=syllabus, object_ids=object_ids,
            target_table_index=target_table_index, table_code=table_code,
            block_config=getattr(block, "config", None),
        )

    @classmethod
    def _append_custom_columns_to_tables(
        cls,
        tables: list,
        custom_columns: list[dict] | None,
        template_id: int | None = None,
        syllabus: Syllabus | None = None,
        object_ids: list[str] | None = None,
        target_table_index: int = 0,
        table_code: str | None = None,
        block_config: dict | None = None,
    ) -> None:
        """Chèn cột tùy biến vào bảng theo loại (KV, lịch giảng dạy, tín chỉ)."""
        if not tables or not custom_columns or target_table_index >= len(tables):
            return
        table = tables[target_table_index]
        if not getattr(table, "rows", None) or len(table.rows) == 0:
            return

        if cls._is_key_value_table(table):
            cls._append_key_value_rows(table, custom_columns)
            return

        if table_code in APPEND_ALL_TABLES:
            cls._append_schedule_custom_columns(table, custom_columns, syllabus, object_ids)
            cls._apply_column_width(table, table_code=table_code, block_config=block_config)
            return

        if table_code == "credit":
            grid_cols, hybrid_cols = cls._split_credit_custom_columns(custom_columns)
            cls._append_horizontal_custom_columns(table, grid_cols, syllabus, object_ids)
            cls._append_credit_hybrid_rows(table, hybrid_cols, syllabus, object_ids)
            return

        cls._append_horizontal_custom_columns(table, custom_columns, syllabus, object_ids)

        if table_code in NESTED_TABLES:
            cls._merge_nested_custom_columns(table, custom_columns)

    # [Kỹ thuật: Hybrid Table Splitting (Tách cột bảng động)]
    # Khi bảng tín chỉ có >= 2 cột tùy biến, cột số giữ nguyên theo chiều ngang
    # còn cột văn bản dài được tách xuống hàng gộp ô phía dưới để tránh vỡ bố
    # cục trang Word khi có quá nhiều cột hẹp.
    @staticmethod
    def _split_credit_custom_columns(
        custom_columns: list[dict] | None,
    ) -> tuple[list[dict], list[dict]]:
        """Tách custom columns của bảng credit: từ 2 cột trở lên thì cột text xuống hàng hybrid."""
        if not custom_columns or len(custom_columns) < 2:
            return list(custom_columns or []), []
        grid_cols, hybrid_cols = [], []
        for col in custom_columns:
            col_type = str(col.get("column_type") or "text").strip().lower()
            target = grid_cols if col_type in CREDIT_NUMERIC_COLUMN_TYPES else hybrid_cols
            target.append(col)
        return grid_cols, hybrid_cols

    @classmethod
    def _append_horizontal_custom_columns(
        cls,
        table,
        custom_columns: list[dict] | None,
        syllabus: Syllabus | None,
        object_ids: list[str] | None,
    ) -> None:
        """Thêm các cột tùy biến theo chiều ngang vào bên phải bảng."""
        if not custom_columns:
            return
        for col in custom_columns:
            table.add_column(Inches(1.0))
            table.rows[0].cells[-1].text = col.get("column_label", "")
            for row_idx, row in enumerate(table.rows[1:], start=1):
                obj_id = object_ids[row_idx - 1] if object_ids and row_idx <= len(object_ids) else str(row_idx)
                row.cells[-1].text = cls._resolve_custom_value(col, syllabus, obj_id)

    @classmethod
    def _append_credit_hybrid_rows(
        cls,
        table,
        hybrid_cols: list[dict] | None,
        syllabus: Syllabus | None,
        object_ids: list[str] | None,
    ) -> None:
        """Thêm các hàng gộp ô ở cuối bảng tín chỉ cho các cột văn bản."""
        if not hybrid_cols or not getattr(table, "rows", None):
            return
        grid_len = len(table.rows[0].cells)
        if grid_len <= 0:
            return
        obj_id = object_ids[0] if object_ids else "1"
        split_col = max(1, grid_len // 2)
        for idx in range(0, len(hybrid_cols), 2):
            row = table.add_row()
            left_col = hybrid_cols[idx]
            right_col = hybrid_cols[idx + 1] if idx + 1 < len(hybrid_cols) else None
            if right_col is None or grid_len < 2:
                cls._merge_and_fill_credit_cell(row, 0, grid_len - 1, left_col, syllabus, obj_id)
                continue
            cls._merge_and_fill_credit_cell(row, 0, split_col - 1, left_col, syllabus, obj_id)
            cls._merge_and_fill_credit_cell(row, split_col, grid_len - 1, right_col, syllabus, obj_id)

    @classmethod
    def _merge_and_fill_credit_cell(
        cls,
        row,
        start_col: int,
        end_col: int,
        col: dict,
        syllabus: Syllabus | None,
        obj_id: str,
    ) -> None:
        """Gộp ô theo phạm vi cột và điền cặp nhãn-giá trị cho bảng tín chỉ."""
        cell = row.cells[start_col]
        if end_col > start_col:
            cell.merge(row.cells[end_col])
        label = (col.get("column_label") or col.get("column_key") or "Tùy biến").strip()
        value = cls._resolve_custom_value(col, syllabus, obj_id)
        cell.text = ""
        para = cell.paragraphs[0]
        para.clear()
        lbl_run = para.add_run(f"{label}: ")
        lbl_run.bold = True
        para.add_run(str(value))
    @staticmethod
    def _detect_schedule_group_key(table) -> str:
        """Xác định nhóm lớp của bảng lịch giảng dạy từ đoạn văn đứng trước."""
        prev = table._element.getprevious()
        if prev is None:
            return "morning"
        prev_text = "".join(prev.itertext()).strip().lower()
        if "thực hành" in prev_text or "practice" in prev_text:
            return "practice"
        if "chiều" in prev_text or "tối" in prev_text or "evening" in prev_text:
            return "evening"
        return "morning"

    @classmethod
    def _resolve_schedule_row_custom_value(
        cls,
        col: dict,
        syllabus: Syllabus | None,
        group_key: str,
        session_no: str,
        fallback_obj_id: str,
    ) -> str:
        """Tra cứu giá trị cột tùy biến cho từng dòng buổi học theo nhóm lớp."""
        fallback = col.get("default_value", "") or "-"
        col_key = col.get("column_key")
        if not syllabus or not col_key:
            return str(fallback)

        candidates = [f"{group_key}_{session_no}", str(fallback_obj_id), str(session_no)]
        matched = {
            v.object_id: v.value
            for v in CustomColumnValue.objects.filter(
                column__column_key=col_key,
                object_id__in=candidates,
            )
        }
        for key in candidates:
            if key in matched and matched[key] is not None:
                return str(matched[key] or fallback)
        return str(fallback)

    @classmethod
    def _append_schedule_custom_columns(
        cls,
        table,
        custom_columns: list[dict],
        syllabus: Syllabus | None,
        object_ids: list[str] | None,
    ) -> None:
        """Chèn cột tùy biến vào bảng kế hoạch giảng dạy có gộp tiêu đề."""
        if not getattr(table, "rows", None) or len(table.rows) < 4:
            return
        header_count = cls._detect_schedule_header_count(table)
        has_total = cls._has_schedule_total_row(table)
        data_end_idx = len(table.rows) - 1 if has_total else len(table.rows)
        group_key = cls._detect_schedule_group_key(table)

        for col in custom_columns:
            table.add_column(Inches(1.0))
            col_idx = len(table.columns) - 1
            if header_count >= 2:
                top_cell = table.cell(0, col_idx)
                bottom_hdr = table.cell(header_count - 2, col_idx)
                top_cell.merge(bottom_hdr)
                top_cell.text = col.get("column_label", "")
                table.cell(header_count - 1, col_idx).text = f"({col_idx + 1})"
            else:
                table.rows[0].cells[col_idx].text = col.get("column_label", "")

            for row_idx in range(header_count, data_end_idx):
                data_offset = row_idx - header_count
                session_no = table.rows[row_idx].cells[0].text.strip() or str(data_offset + 1)
                obj_id = object_ids[data_offset] if object_ids and data_offset < len(object_ids) else session_no
                val_text = cls._resolve_schedule_row_custom_value(
                    col, syllabus, group_key, session_no, obj_id
                )
                table.rows[row_idx].cells[col_idx].text = val_text

            if has_total:
                table.rows[-1].cells[col_idx].text = "x"

        cls._style_schedule_custom_cells(table, header_count, has_total)

    # [Kỹ thuật: Extract Method] Tách style 1 ô cột tùy biến để tránh 3 cấp for.
    @staticmethod
    def _style_single_schedule_custom_cell(
        cell,
        row_idx: int,
        header_count: int,
        data_end_idx: int,
    ) -> None:
        """Áp dụng căn lề và kiểu chữ cho một ô thuộc cột tùy biến lịch học."""
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        is_header = row_idx < header_count - 1
        is_sub_header = row_idx == header_count - 1
        is_data = not is_header and not is_sub_header and row_idx < data_end_idx
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if is_data else WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.size = Pt(9.5)
                if is_header:
                    run.bold = True
                elif is_sub_header:
                    run.italic = True

    @classmethod
    def _style_schedule_custom_cells(cls, table, header_count: int, has_total: bool) -> None:
        """Căn chỉnh và định dạng font cho cột tùy biến mới thêm vào lịch học."""
        if not table.rows:
            return
        data_end_idx = len(table.rows) - 1 if has_total else len(table.rows)
        for row_idx, row in enumerate(table.rows):
            cls._style_single_schedule_custom_cell(row.cells[-1], row_idx, header_count, data_end_idx)

    @staticmethod
    def _detect_schedule_header_count(table) -> int:
        """Xác định số dòng tiêu đề của bảng kế hoạch giảng dạy."""
        for idx, row in enumerate(table.rows):
            cell_0_text = row.cells[0].text.strip() if row.cells else ""
            if "(1)" in cell_0_text:
                return idx + 1
        return 4 if len(table.rows) >= 4 else 1

    @staticmethod
    def _has_schedule_total_row(table) -> bool:
        """Kiểm tra dòng cuối bảng kế hoạch giảng dạy có phải dòng tổng không."""
        if len(table.rows) < 2:
            return False
        last_text = table.rows[-1].cells[0].text.strip().lower()
        return "tổng cộng" in last_text or "total" in last_text

    @classmethod
    def _merge_nested_custom_columns(cls, table, custom_columns: list[dict]) -> None:
        """Gộp dọc các cột tùy biến cấp root theo nhóm của cột đầu tiên."""
        if not custom_columns or not table or not table.rows:
            return
        num_core_cols = len(table.rows[0].cells) - len(custom_columns)
        groups = cls._detect_groups_in_column0(table)
        if not groups:
            return
        for col_idx, col in enumerate(custom_columns):
            if col.get("level") != "root":
                continue
            target_col = num_core_cols + col_idx
            cls._merge_column_by_groups(table, target_col, groups)

    @staticmethod
    def _detect_groups_in_column0(table) -> list[tuple[int, int]]:
        """Phát hiện các khoảng hàng cùng nhóm dựa vào các ô gộp ở cột 0."""
        if not table.rows or len(table.rows) < 2:
            return []
        groups = []
        current_start = 1
        for r in range(2, len(table.rows)):
            is_same = (table.cell(r, 0)._tc == table.cell(r - 1, 0)._tc) or (not table.cell(r, 0).text.strip())
            if is_same:
                continue
            groups.append((current_start, r - 1))
            current_start = r
        groups.append((current_start, len(table.rows) - 1))
        return groups

    @staticmethod
    def _merge_column_by_groups(table, col_idx: int, groups: list[tuple[int, int]]) -> None:
        """Gộp các ô trong một cột theo danh sách khoảng hàng đã phát hiện."""
        for start_row, end_row in groups:
            if end_row <= start_row:
                continue
            start_cell = table.cell(start_row, col_idx)
            end_cell = table.cell(end_row, col_idx)
            for r in range(start_row + 1, end_row + 1):
                table.cell(r, col_idx).text = ""
            start_cell.merge(end_cell)
            while len(start_cell.paragraphs) > 1 and not start_cell.paragraphs[-1].text.strip():
                p_el = start_cell.paragraphs[-1]._p
                p_el.getparent().remove(p_el)

    @staticmethod
    def _resolve_column_keys(table, code: str, custom_columns: list[dict] | None = None) -> list[str]:
        """Resolve danh sách column_key cho table."""
        if not table or not table.rows:
            return []
        credit_cols = ["credit_total", "number_theory", "number_practice", "hour_self_study"]
        active_custom = custom_columns
        if code == "credit":
            active_custom, _ = TableManager._split_credit_custom_columns(custom_columns)
        keys = []
        for idx in range(len(table.rows[0].cells)):
            if code == "credit" and idx < len(credit_cols):
                keys.append(credit_cols[idx])
            else:
                custom_idx = idx - len(credit_cols) if code == "credit" else idx
                if active_custom and 0 <= custom_idx < len(active_custom):
                    keys.append(active_custom[custom_idx].get("column_key") or str(idx))
                else:
                    keys.append(str(idx))
        return keys

    @staticmethod
    def _resolve_custom_value(col: dict, syllabus: Syllabus | None, object_id: str) -> str:
        """Tra cứu giá trị cột tùy biến theo object_id hoặc trả về mặc định."""
        fallback = col.get("default_value", "") or "-"
        if not syllabus:
            return str(fallback)
        col_key = col.get("column_key")
        if not col_key:
            return str(fallback)
        val_obj = CustomColumnValue.objects.filter(
            column__column_key=col_key,
            object_id=str(object_id),
        ).first()
        if not val_obj:
            return str(fallback)
        return str(val_obj.value or fallback)

    @staticmethod
    def _build_dynamic_schedule_maps(block_config: dict | None = None):
        """Xây dựng trọng số cột, bản đồ khóa và tọa độ tiêu đề lịch học."""
        raw_acts = resolve_template_schedule_activities(block_config=block_config)
        specs = build_schedule_activity_specs(raw_acts)
        weights = [850, 2600, 900]
        key_map = {"col_session": 0, "col_content": 1, "col_clo": 2}
        coords = {"col_session": (0, 0), "col_content": (0, 1), "col_clo": (0, 2)}

        for idx, spec in enumerate(specs):
            act_col = 3 + 2 * idx
            hrs_col = 4 + 2 * idx
            act_w = 2000 if spec.get("category") == "offline" else 1800
            weights.extend([act_w, 650])
            key_map[spec["act_key"]] = act_col
            key_map[spec["hrs_key"]] = hrs_col
            coords[spec["act_key"]] = (2, act_col)
            coords[spec["hrs_key"]] = (2, hrs_col)

        assess_col = 3 + 2 * len(specs)
        mat_col = 4 + 2 * len(specs)
        weights.extend([1300, 1300])
        key_map["col_assessment"] = assess_col
        key_map["col_material"] = mat_col
        coords["col_assessment"] = (0, assess_col)
        coords["col_material"] = (0, mat_col)
        return weights, key_map, coords

    @classmethod
    def _apply_column_width(
        cls,
        table,
        formula: str | None = None,
        table_code: str | None = None,
        block_config: dict | None = None,
        is_landscape: bool | None = None,
        printable_width: int | None = None,
    ) -> None:
        """Tính toán và áp dụng độ rộng cột cố định vừa vùng in cho bảng."""
        if not getattr(table, "columns", None) or len(table.columns) == 0:
            return
        col_count = len(table.columns)
        is_schedule = table_code in APPEND_ALL_TABLES
        use_landscape = is_landscape if is_landscape is not None else (is_schedule or col_count >= 10)
        target_width = printable_width or (
            cls.PRINTABLE_LANDSCAPE_TABLE_WIDTH if use_landscape else cls.PRINTABLE_TABLE_WIDTH
        )
        weights = cls._resolve_weights(formula, col_count, is_schedule, block_config=block_config)

        if not weights:
            col_width = int(target_width / col_count)
            col_widths = [col_width] * col_count
        else:
            total_w = sum(weights)
            col_widths = [int(target_width * (w / total_w)) for w in weights]

        table.autofit = False
        cls._apply_widths_to_cells(table, col_widths)
        cls._apply_compact_table_layout(table, col_count)

    @classmethod
    def _resolve_weights(
        cls,
        formula: str | None,
        col_count: int,
        is_schedule: bool,
        block_config: dict | None = None,
    ) -> list[float] | None:
        """Phân tích trọng số cột từ công thức hoặc cấu hình lịch giảng dạy."""
        if formula and isinstance(formula, str):
            tokens = re.findall(r"\d+(?:\.\d+)?", formula)
            parsed = [float(t) for t in tokens if float(t) > 0]
            if len(parsed) == col_count and sum(parsed) > 0:
                return parsed
            if 0 < len(parsed) < col_count:
                extra = 1.2 if is_schedule else (sum(parsed) / len(parsed))
                parsed.extend([extra] * (col_count - len(parsed)))
                return parsed
            if len(parsed) > col_count > 0:
                return parsed[:col_count]
        if is_schedule:
            base, _, _ = cls._build_dynamic_schedule_maps(block_config)
            if col_count > len(base):
                base.extend([1200] * (col_count - len(base)))
            return base[:col_count]
        return None

    @staticmethod
    def _set_table_grid_and_width(table, dxa_widths: list[int]) -> None:
        """Ghi tổng bề rộng, kiểu layout cố định và tblGrid vào XML bảng."""
        tbl = table._tbl
        tbl_pr = tbl.tblPr
        if tbl_pr is None:
            tbl_pr = etree.Element(wtag("tblPr"))
            tbl.insert(0, tbl_pr)

        tbl_w = tbl_pr.find(wtag("tblW"))
        if tbl_w is None:
            tbl_w = etree.SubElement(tbl_pr, wtag("tblW"))
        tbl_w.set(wtag("w"), str(sum(dxa_widths)))
        tbl_w.set(wtag("type"), "dxa")

        tbl_layout = tbl_pr.find(wtag("tblLayout"))
        if tbl_layout is None:
            tbl_layout = etree.SubElement(tbl_pr, wtag("tblLayout"))
        tbl_layout.set(wtag("type"), "fixed")

        tbl_grid = tbl.find(wtag("tblGrid"))
        if tbl_grid is None:
            tbl_grid = etree.Element(wtag("tblGrid"))
            tbl.insert(1, tbl_grid)
        tbl_grid.clear()
        for w in dxa_widths:
            gc = etree.SubElement(tbl_grid, wtag("gridCol"))
            gc.set(wtag("w"), str(w))

    # [Kỹ thuật: Tính độ rộng ô theo OOXML gridSpan]
    # Với ô đã gộp cột (merged cell), độ rộng thực phải bằng tổng độ rộng các
    # cột con mà nó chiếm (đọc từ thẻ w:gridSpan) thay vì chỉ 1 cột đơn lẻ.
    @classmethod
    def _apply_widths_to_cells(cls, table, col_widths: list) -> None:
        """Áp dụng độ rộng dxa cho từng ô bảng có xét đến thuộc tính gridSpan."""
        dxa_widths = [max(300, int(int(w) / 635)) for w in col_widths]
        cls._set_table_grid_and_width(table, dxa_widths)

        for tr in table._tbl.findall(wtag("tr")):
            col_cursor = 0
            for tc in tr.findall(wtag("tc")):
                tc_pr = tc.find(wtag("tcPr"))
                if tc_pr is None:
                    tc_pr = etree.Element(wtag("tcPr"))
                    tc.insert(0, tc_pr)
                grid_span_el = tc_pr.find(wtag("gridSpan"))
                span = int(grid_span_el.get(wtag("val"), "1")) if grid_span_el is not None else 1
                span_end = min(col_cursor + span, len(dxa_widths))
                span_dxa = sum(dxa_widths[col_cursor:span_end]) if col_cursor < len(dxa_widths) else 300
                tc_w = tc_pr.find(wtag("tcW"))
                if tc_w is None:
                    tc_w = etree.SubElement(tc_pr, wtag("tcW"))
                tc_w.set(wtag("w"), str(span_dxa))
                tc_w.set(wtag("type"), "dxa")
                col_cursor += span

    # [Kỹ thuật: Extract Method (SRP) làm phẳng 4 cấp for lồng nhau]
    # Tách việc giới hạn cỡ chữ của 1 ô ra helper riêng để _apply_compact_table_layout
    # chỉ còn 2 cấp duyệt (hàng -> ô) kết hợp tập `visited` tránh xử lý ô gộp 2 lần.
    @staticmethod
    def _cap_cell_font_size(cell, max_pt) -> None:
        """Giới hạn cỡ chữ tối đa cho toàn bộ run trong một ô bảng."""
        for p in cell.paragraphs:
            for run in p.runs:
                if run.font.size is None or run.font.size > max_pt:
                    run.font.size = max_pt

    @classmethod
    def _apply_compact_table_layout(cls, table, col_count: int) -> None:
        """Thu gọn padding ô và cỡ chữ khi bảng có số lượng cột lớn."""
        if col_count < COMPACT_COL_THRESHOLD:
            return
        lr_margin = 45 if col_count >= ULTRA_COMPACT_COL_THRESHOLD else 60
        tb_margin = 35 if col_count >= ULTRA_COMPACT_COL_THRESHOLD else 45
        tbl_pr = table._tbl.tblPr
        if tbl_pr is not None:
            cell_mar = tbl_pr.find(wtag("tblCellMar"))
            if cell_mar is None:
                cell_mar = etree.SubElement(tbl_pr, wtag("tblCellMar"))
            cell_mar.clear()
            for side, val in (("top", tb_margin), ("bottom", tb_margin), ("left", lr_margin), ("right", lr_margin)):
                el = etree.SubElement(cell_mar, wtag(side))
                el.set(wtag("w"), str(val))
                el.set(wtag("type"), "dxa")

        max_pt = Pt(8.5) if col_count >= ULTRA_COMPACT_COL_THRESHOLD else Pt(9.0)
        visited = set()
        for row in table.rows:
            for cell in row.cells:
                if cell._tc in visited:
                    continue
                visited.add(cell._tc)
                cls._cap_cell_font_size(cell, max_pt)

    COLUMN_KEY_PATTERNS = {
        "credit": {
            "credit_total": ["tổng", "total"],
            "number_theory": ["lý thuyết", "theory"],
            "number_practice": ["thực hành", "practice"],
            "hour_self_study": ["tự học", "self"],
        },
        "requirement_subject": {
            "col_index": ["stt", "no."],
            "col_name": ["môn học điều kiện", "requirements"],
            "col_code": ["mã môn", "code"],
        },
        "objective_outcomes": {
            "col_objective": ["mục tiêu", "objective"],
            "col_content": ["mô tả", "content", "nội dung"],
            "col_plo": ["plo", "cđr ctđt"],
        },
        "objectives_and_outcomes": {
            "col_objective": ["mục tiêu", "objective"],
            "col_content": ["mô tả", "content", "nội dung"],
            "col_plo": ["plo", "cđr ctđt"],
        },
        "course_learning_outcomes": {
            "col_co": ["co", "mục tiêu"],
            "col_clo": ["clo", "cđr môn học"],
            "col_content": ["nội dung", "content"],
        },
        "learning_material": {
            "col_index": ["stt", "no."],
            "col_name": ["tên tài liệu", "title"],
            "col_author": ["tác giả", "author"],
            "col_type": ["loại", "type"],
        },
        "assessment_method": {
            "col_type": ["thành phần đánh giá", "loại đánh giá", "type"],
            "col_method": ["bài đánh giá", "hình thức", "method", "assessment methods"],
            "col_time": ["thời điểm", "time"],
            "col_clo": ["cđr môn học", "clo"],
            "col_weight": ["tỷ lệ", "tỉ lệ", "weight", "%"],
        },
        "assessment_methods": {
            "col_type": ["thành phần đánh giá", "loại đánh giá", "type"],
            "col_method": ["bài đánh giá", "hình thức", "method", "assessment methods"],
            "col_time": ["thời điểm", "time"],
            "col_clo": ["cđr môn học", "clo"],
            "col_weight": ["tỷ lệ", "tỉ lệ", "weight", "%"],
        },
    }

    TABLE_COLUMN_KEY_MAP = {
        "credit": {
            "credit_total": 0,
            "number_theory": 1,
            "number_practice": 2,
            "hour_self_study": 3,
        },
        "requirement_subject": {
            "col_index": 0,
            "col_name": 1,
            "col_code": 2,
        },
        "objective_outcomes": {
            "col_objective": 0,
            "col_content": 1,
            "col_plo": 2,
        },
        "objectives_and_outcomes": {
            "col_objective": 0,
            "col_content": 1,
            "col_plo": 2,
        },
        "course_learning_outcomes": {
            "col_co": 0,
            "col_clo": 1,
            "col_content": 2,
        },
        "learning_material": {
            "col_index": 0,
            "col_name": 1,
            "col_author": 2,
            "col_type": 3,
        },
        "assessment_method": {
            "col_type": 0,
            "col_method": 1,
            "col_time": 2,
            "col_clo": 3,
            "col_weight": 4,
        },
        "assessment_methods": {
            "col_type": 0,
            "col_method": 1,
            "col_time": 2,
            "col_clo": 3,
            "col_weight": 4,
        },
    }

    KV_KEY_PATTERNS = {
        "lecturer_info": {
            "faculty": ["khoa", "bộ môn", "faculty"],
            "lecturer": ["giảng viên", "academics", "lecturer"],
            "email": ["email"],
            "room": ["phòng", "room"],
        }
    }

    @classmethod
    def _apply_label_overrides_to_table(
        cls,
        table,
        table_code: str,
        label_overrides: dict,
        block_config: dict | None = None,
    ) -> None:
        """Áp dụng ghi đè nhãn tiêu đề cho bảng dạng lưới hoặc key-value."""
        if not table or not getattr(table, "rows", None) or not table.rows:
            return
        if not label_overrides or not isinstance(label_overrides, dict):
            return
        if cls._is_key_value_table(table):
            cls._apply_kv_label_overrides(table, table_code, label_overrides)
            return
        cls._apply_grid_label_overrides(table, table_code, label_overrides, block_config=block_config)

    @classmethod
    def _apply_grid_label_overrides(
        cls,
        table,
        table_code: str,
        label_overrides: dict,
        block_config: dict | None = None,
    ) -> None:
        """Cập nhật nhãn tiêu đề cột cho bảng dạng lưới và lịch giảng dạy."""
        overrides = (label_overrides or {}).get(table_code, {})
        if not overrides or not table.rows:
            return

        key_map = cls.TABLE_COLUMN_KEY_MAP.get(table_code, {})
        if table_code in {"teaching_schedule", "teaching_sessions"}:
            _, dyn_key_map, dyn_coords = cls._build_dynamic_schedule_maps(block_config)
            for key, (r, c) in dyn_coords.items():
                if key in overrides and r < len(table.rows) and c < len(table.columns):
                    cls._update_cell_text(table.cell(r, c), str(overrides[key]))
            merged_map = {**key_map, **dyn_key_map}
            for key, val in overrides.items():
                if key.startswith("custom_") and key in merged_map:
                    c_idx = merged_map[key]
                    if c_idx < len(table.columns):
                        cls._update_cell_text(table.cell(0, c_idx), str(val))
            return

        col_patterns = cls.COLUMN_KEY_PATTERNS.get(table_code, {})
        for col_idx, cell in enumerate(table.rows[0].cells):
            key = (
                cls._match_header_key(cell.text, col_patterns)
                or cls._get_key_by_index(key_map, col_idx)
                or f"col_{col_idx}"
            )
            if not key or key not in overrides:
                continue
            cls._update_cell_text(cell, str(overrides[key]))

    @classmethod
    def _apply_kv_label_overrides(cls, table, table_code: str, label_overrides: dict) -> None:
        """Cập nhật nhãn cột đầu tiên cho bảng dạng key-value theo từ khóa."""
        overrides = (label_overrides or {}).get(table_code, {})
        patterns = cls.KV_KEY_PATTERNS.get(table_code, {})
        if not overrides or not patterns:
            return
        for row in table.rows:
            if not row.cells:
                continue
            cell_label = row.cells[0]
            matched_key = cls._match_header_key(cell_label.text, patterns)
            if not matched_key or matched_key not in overrides:
                continue
            cls._update_cell_text(cell_label, str(overrides[matched_key]))

    @staticmethod
    def _match_header_key(text: str, patterns: dict) -> str | None:
        """Khớp nội dung tiêu đề với danh sách từ khóa để tìm khóa cột."""
        text_lower = (text or "").strip().lower()
        if not text_lower:
            return None
        for key, keywords in patterns.items():
            if any(kw in text_lower for kw in keywords):
                return key
        return None

    @staticmethod
    def _get_key_by_index(key_map: dict, index: int) -> str | None:
        """Tìm tên khóa cột tương ứng với chỉ số cột trong key_map."""
        if not key_map:
            return None
        for k, idx in key_map.items():
            if idx == index:
                return k
        return None

    @staticmethod
    def _update_cell_text(cell, new_text: str) -> None:
        """Cập nhật nội dung văn bản của ô bảng nhưng vẫn giữ định dạng run."""
        if not cell.paragraphs:
            cell.text = new_text
            return
        p = cell.paragraphs[0]
        if not p.runs:
            p.text = new_text
            return
        p.runs[0].text = new_text
        for r in p.runs[1:]:
            r.text = ""

    @staticmethod
    def _is_key_value_table(table) -> bool:
        """Bảng key-value: 2 cột, mỗi row là [label, value]."""
        if not getattr(table, "rows", None) or len(table.rows) == 0:
            return False
        return len(table.rows[0].cells) == 2 and len(table.rows) >= 2

    @staticmethod
    def _append_key_value_rows(table, custom_columns: list[dict]) -> None:
        """Thêm các hàng nhãn-giá trị tùy biến vào cuối bảng key-value."""
        col_widths = (Inches(2.275), Inches(4.225))
        for col in custom_columns:
            new_row = table.add_row()
            new_row.cells[0].text = col.get("column_label", "")
            new_row.cells[1].text = col.get("default_value", "") or "-"
            new_row.cells[0].width = col_widths[0]
            new_row.cells[1].width = col_widths[1]
