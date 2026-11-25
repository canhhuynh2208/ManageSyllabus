"""Tiện ích trích xuất, phân loại và cấu hình hoạt động buổi học (TeachingSessionActivity)."""

DEFAULT_SCHEDULE_ACTIVITIES = [
    {"id": 3, "name": "Tự học (Self-study)"},
    {"id": 1, "name": "Hoạt động trên lớp (Offline)"},
    {"id": 2, "name": "Hoạt động trực tuyến (Online)"},
]

CATEGORY_SORT_ORDER = {"self_study": 0, "offline": 1, "online": 2}

STANDARD_HEADER_LABELS = {
    "self_study": "Tự học/Self-study",
    "offline": "Trực tiếp/FTF\nLý thuyết/Theory",
    "online": "Trực tuyến (nếu có)/Online (if any)\nLý thuyết/Theory",
}

STANDARD_COLUMN_KEYS = {
    "self_study": ("col_self_act", "col_self_hrs"),
    "offline": ("col_ftf_act", "col_ftf_hrs"),
    "online": ("col_online_act", "col_online_hrs"),
}


def classify_activity_category(type_name: str = "", type_code: str = "") -> str:
    """Phân loại hoạt động về 3 nhóm chuẩn bảng đề cương: self_study, online, offline."""
    code = (type_code or "").strip().lower()
    if code in {"self_study", "self"}:
        return "self_study"
    if code == "online":
        return "online"
    if code in {"offline", "ftf", "direct"}:
        return "offline"

    name = (type_name or "").strip().lower()
    if "tự học" in name or "self" in name:
        return "self_study"
    if "trực tuyến" in name or "online" in name:
        return "online"
    if any(kw in name for kw in ("trực tiếp", "trên lớp", "offline", "ftf")):
        return "offline"
    return ""


def normalize_activity_types_config(raw_list) -> list[dict]:
    """Chuẩn hóa danh sách activity_types từ cấu hình JSON."""
    if not isinstance(raw_list, list):
        return []
    normalized = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        normalized.append({"id": item.get("id"), "name": name})
    return normalized


def get_default_schedule_activities() -> list[dict]:
    """Lấy 3 hoạt động mặc định từ DB theo thứ tự cột chuẩn của bảng kế hoạch giảng dạy."""
    try:
        from syllabuses.models import TeachingActivityType

        db_items = list(TeachingActivityType.objects.all().values("id", "name"))
    except Exception:
        db_items = []

    if not db_items:
        return [dict(item) for item in DEFAULT_SCHEDULE_ACTIVITIES]

    standard_items = [
        item for item in db_items
        if classify_activity_category(item.get("name", "")) in CATEGORY_SORT_ORDER
    ]
    base_list = standard_items if standard_items else db_items[:3]
    base_list.sort(
        key=lambda x: CATEGORY_SORT_ORDER.get(
            classify_activity_category(x.get("name", "")), 99
        )
    )
    return [{"id": x["id"], "name": x["name"]} for x in base_list]


def _find_schedule_block_on_template(template):
    """Tìm TemplateBlock của mục teaching_schedule trên một TemplateSyllabus."""
    if not template:
        return None
    try:
        blocks = template.blocks.filter(is_active=True)
        for blk in blocks:
            cfg = blk.config or {}
            code = (cfg.get("table_code") or cfg.get("code") or blk.code or "").lower()
            if code in {"teaching_schedule", "teaching_sessions"}:
                return blk
    except Exception:
        return None
    return None


def resolve_template_schedule_activities(
    template=None,
    block_config: dict | None = None,
) -> list[dict]:
    """Trả về danh sách activity_types áp dụng cho block hoặc phiên bản TemplateSyllabus."""
    if isinstance(block_config, dict) and "activity_types" in block_config:
        configured = normalize_activity_types_config(block_config.get("activity_types"))
        if configured:
            return configured

    schedule_block = _find_schedule_block_on_template(template)
    if schedule_block and isinstance(schedule_block.config, dict):
        configured = normalize_activity_types_config(
            schedule_block.config.get("activity_types")
        )
        if configured:
            return configured

    return get_default_schedule_activities()


def _resolve_header_label(name: str, category: str) -> str:
    """Xác định tiêu đề nhóm cột ở dòng 1 bảng DOCX."""
    default_names = {x["name"].lower() for x in DEFAULT_SCHEDULE_ACTIVITIES}
    if category in STANDARD_HEADER_LABELS and name.strip().lower() in default_names:
        return STANDARD_HEADER_LABELS[category]
    return name


def build_schedule_activity_specs(activity_types: list[dict] | None = None) -> list[dict]:
    """Sinh thông số cột đầy đủ (id, name, category, header_label, act_key, hrs_key)."""
    items = normalize_activity_types_config(activity_types)
    if not items:
        items = get_default_schedule_activities()

    used_categories = set()
    specs = []
    for idx, item in enumerate(items):
        name = item["name"]
        raw_id = item.get("id")
        category = classify_activity_category(name)
        use_std_key = bool(category in STANDARD_COLUMN_KEYS and category not in used_categories)
        if use_std_key:
            used_categories.add(category)
            act_key, hrs_key = STANDARD_COLUMN_KEYS[category]
        else:
            suffix = raw_id if raw_id is not None else idx
            act_key, hrs_key = f"col_act_{suffix}", f"col_hrs_{suffix}"

        specs.append({
            "id": raw_id,
            "name": name,
            "category": category,
            "header_label": _resolve_header_label(name, category),
            "act_key": act_key,
            "hrs_key": hrs_key,
        })
    return specs


def _matches_target_activity(act: dict, target) -> bool:
    """Kiểm tra một bản ghi hoạt động có khớp với ID hoặc nhóm hoạt động mục tiêu không."""
    type_obj = act.get("activity_type") if isinstance(act.get("activity_type"), dict) else {}
    type_id = act.get("activity_type_id") or type_obj.get("id")
    if isinstance(target, int) or (isinstance(target, str) and target.isdigit()):
        return str(type_id) == str(target)

    type_name = type_obj.get("name") or act.get("type_name") or ""
    type_code = act.get("type_code") or type_obj.get("code") or ""
    return classify_activity_category(type_name, type_code) == str(target).strip().lower()


def _extract_from_activity_list(acts: list, target) -> tuple[bool, str, float]:
    """Quét danh sách session_activities để gom nội dung và tổng giờ."""
    contents = []
    total_hours = 0.0
    matched = False
    for act in acts:
        if not isinstance(act, dict) or not _matches_target_activity(act, target):
            continue
        matched = True
        raw_text = act.get("content") if act.get("content") is not None else act.get("activity")
        text = (raw_text or "").strip()
        if text:
            contents.append(text)
        total_hours += float(act.get("hours") or 0)
    return matched, "\n".join(contents), total_hours


def extract_session_activity(
    session_item: dict,
    target,
    fallback_category: str = "",
) -> tuple[str, float]:
    """Trích xuất (content, hours) cho một hoạt động, hỗ trợ fallback dữ liệu cũ."""
    if not isinstance(session_item, dict):
        return "", 0.0

    acts = session_item.get("session_activities")
    if acts is None:
        acts = session_item.get("activities")

    if isinstance(acts, list) and len(acts) > 0:
        matched, text, hrs = _extract_from_activity_list(acts, target)
        if matched:
            return text, hrs
        is_draft_target = isinstance(target, str) and target.startswith("draft_")
        if is_draft_target and fallback_category:
            _, fb_text, fb_hrs = _extract_from_activity_list(acts, fallback_category)
            return fb_text, fb_hrs
        return "", 0.0

    legacy_key = (
        target
        if isinstance(target, str) and target in {"self_study", "offline", "online"}
        else fallback_category
    )
    if legacy_key in {"self_study", "offline", "online"}:
        legacy_text = (session_item.get(f"{legacy_key}_activity") or "").strip()
        legacy_hours = float(session_item.get(f"{legacy_key}_hours") or 0)
        return legacy_text, legacy_hours

    return "", 0.0
