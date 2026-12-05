from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("syllabuses", "0021_remove_teaching_activity_type"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="referencesubsection",
            name="reference_code",
        ),
    ]
