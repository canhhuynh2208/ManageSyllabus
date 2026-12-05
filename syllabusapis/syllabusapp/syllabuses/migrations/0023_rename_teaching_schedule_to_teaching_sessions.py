from django.db import migrations


def rename_teaching_schedule_to_sessions(apps, schema_editor):
    SubSection = apps.get_model("syllabuses", "SubSection")
    TemplateSubSection = apps.get_model("syllabuses", "TemplateSubSection")
    TemplateBlock = apps.get_model("syllabuses", "TemplateBlock")
    CustomColumn = apps.get_model("syllabuses", "CustomColumn")
    TemplateSyllabus = apps.get_model("syllabuses", "TemplateSyllabus")

    SubSection.objects.filter(code="teaching_schedule").update(code="teaching_sessions")
    TemplateSubSection.objects.filter(code="teaching_schedule").update(code="teaching_sessions")
    CustomColumn.objects.filter(table_code="teaching_schedule").update(table_code="teaching_sessions")

    for blk in TemplateBlock.objects.all():
        changed = False
        if blk.code == "teaching_schedule":
            blk.code = "teaching_sessions"
            changed = True
        if blk.xml_template and "teaching_schedule" in blk.xml_template:
            blk.xml_template = blk.xml_template.replace("teaching_schedule", "teaching_sessions")
            changed = True
        cfg = dict(blk.config or {})
        if cfg.get("code") == "teaching_schedule":
            cfg["code"] = "teaching_sessions"
            changed = True
        if cfg.get("table_code") == "teaching_schedule":
            cfg["table_code"] = "teaching_sessions"
            changed = True
        if changed:
            blk.config = cfg
            blk.save()

    for tpl in TemplateSyllabus.objects.all():
        layout = tpl.block_layout
        if not isinstance(layout, dict):
            continue
        changed = False
        for section_key in ("label_overrides", "column_styles", "block_styles", "block_configs"):
            sub_dict = layout.get(section_key)
            if isinstance(sub_dict, dict) and "teaching_schedule" in sub_dict:
                val = sub_dict.pop("teaching_schedule")
                if "teaching_sessions" not in sub_dict:
                    sub_dict["teaching_sessions"] = val
                changed = True
        if changed:
            tpl.block_layout = layout
            tpl.save(update_fields=["block_layout"])


class Migration(migrations.Migration):

    dependencies = [
        ("syllabuses", "0022_remove_reference_code"),
    ]

    operations = [
        migrations.RunPython(rename_teaching_schedule_to_sessions, migrations.RunPython.noop),
    ]
