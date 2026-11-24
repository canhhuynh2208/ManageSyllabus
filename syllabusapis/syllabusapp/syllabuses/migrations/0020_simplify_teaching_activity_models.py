from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('syllabuses', '0019_remove_teaching_session_fixed_activity_columns'),
    ]

    operations = [
        # Xóa các cột dư thừa khỏi TeachingActivityType
        migrations.RemoveField(model_name='teachingactivitytype', name='code'),
        migrations.RemoveField(model_name='teachingactivitytype', name='color'),
        migrations.RemoveField(model_name='teachingactivitytype', name='position'),
        migrations.RemoveField(model_name='teachingactivitytype', name='is_active'),
        # Đổi tên cột activity -> content trong TeachingSessionActivity
        migrations.RenameField(
            model_name='teachingsessionactivity',
            old_name='activity',
            new_name='content',
        ),
        # Bỏ ordering cũ dùng activity_type__position
        migrations.AlterModelOptions(
            name='teachingsessionactivity',
            options={},
        ),
    ]
