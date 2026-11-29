from django.db import migrations, models


def copy_activity_type_names(apps, schema_editor):
    TeachingSessionActivity = apps.get_model("syllabuses", "TeachingSessionActivity")
    session_counters = {}
    activities = (
        TeachingSessionActivity.objects.select_related("activity_type")
        .order_by("teaching_session_id", "activity_type_id", "id")
    )
    for act in activities:
        sid = act.teaching_session_id
        pos = session_counters.get(sid, 0)
        session_counters[sid] = pos + 1
        type_name = getattr(act.activity_type, "name", "") if act.activity_type_id else ""
        act.name = (type_name or f"Hoạt động {pos + 1}")[:150]
        act.position = pos
        act.save(update_fields=["name", "position"])


class Migration(migrations.Migration):

    dependencies = [
        ("syllabuses", "0020_simplify_teaching_activity_models"),
    ]

    operations = [
        migrations.AddField(
            model_name="teachingsessionactivity",
            name="name",
            field=models.CharField(default="", max_length=150),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="teachingsessionactivity",
            name="position",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.RunPython(copy_activity_type_names, migrations.RunPython.noop),
        migrations.AlterUniqueTogether(
            name="teachingsessionactivity",
            unique_together=set(),
        ),
        migrations.RemoveField(
            model_name="teachingsessionactivity",
            name="activity_type",
        ),
        migrations.AlterModelOptions(
            name="teachingsessionactivity",
            options={"ordering": ["position", "id"]},
        ),
        migrations.DeleteModel(
            name="TeachingActivityType",
        ),
    ]
