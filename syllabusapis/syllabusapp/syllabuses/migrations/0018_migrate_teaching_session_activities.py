from django.db import migrations


def migrate_session_activities(apps, schema_editor):
    TeachingActivityType = apps.get_model("syllabuses", "TeachingActivityType")
    TeachingSession = apps.get_model("syllabuses", "TeachingSession")
    TeachingSessionActivity = apps.get_model("syllabuses", "TeachingSessionActivity")

    # 1. Seed 3 loại hoạt động mặc định
    default_types = [
        {
            "code": "offline",
            "name": "Hoạt động trên lớp (Offline)",
            "color": "text-blue-600",
            "position": 1,
        },
        {
            "code": "online",
            "name": "Hoạt động trực tuyến (Online)",
            "color": "text-green-600",
            "position": 2,
        },
        {
            "code": "self_study",
            "name": "Tự học (Self-study)",
            "color": "text-purple-600",
            "position": 3,
        },
    ]

    type_map = {}
    for item in default_types:
        obj, _ = TeachingActivityType.objects.get_or_create(
            code=item["code"],
            defaults={
                "name": item["name"],
                "color": item["color"],
                "position": item["position"],
                "is_active": True,
            },
        )
        type_map[item["code"]] = obj

    # 2. Migrate dữ liệu từ 6 cột cũ sang bảng TeachingSessionActivity
    for session in TeachingSession.objects.all():
        # Offline
        if hasattr(session, "offline_activity") or hasattr(session, "offline_hours"):
            off_act = getattr(session, "offline_activity", None) or ""
            off_hrs = float(getattr(session, "offline_hours", 0) or 0)
            if off_act or off_hrs > 0:
                TeachingSessionActivity.objects.update_or_create(
                    teaching_session=session,
                    activity_type=type_map["offline"],
                    defaults={"activity": off_act, "hours": off_hrs},
                )

        # Online
        if hasattr(session, "online_activity") or hasattr(session, "online_hours"):
            on_act = getattr(session, "online_activity", None) or ""
            on_hrs = float(getattr(session, "online_hours", 0) or 0)
            if on_act or on_hrs > 0:
                TeachingSessionActivity.objects.update_or_create(
                    teaching_session=session,
                    activity_type=type_map["online"],
                    defaults={"activity": on_act, "hours": on_hrs},
                )

        # Self-study
        if hasattr(session, "self_study_activity") or hasattr(session, "self_study_hours"):
            self_act = getattr(session, "self_study_activity", None) or ""
            self_hrs = float(getattr(session, "self_study_hours", 0) or 0)
            if self_act or self_hrs > 0:
                TeachingSessionActivity.objects.update_or_create(
                    teaching_session=session,
                    activity_type=type_map["self_study"],
                    defaults={"activity": self_act, "hours": self_hrs},
                )


def reverse_migration(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("syllabuses", "0017_add_teaching_activity_models"),
    ]

    operations = [
        migrations.RunPython(migrate_session_activities, reverse_migration),
    ]
