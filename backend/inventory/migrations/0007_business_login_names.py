from django.db import migrations, models


def copy_login_names(apps, schema_editor):
    Membership = apps.get_model("inventory", "Membership")
    for member in Membership.objects.using(schema_editor.connection.alias).select_related("user").iterator():
        member.login_name = member.user.username
        member.save(update_fields=["login_name"])


class Migration(migrations.Migration):
    dependencies = [("inventory", "0006_payment")]
    operations = [
        migrations.AddField(model_name="membership", name="login_name", field=models.CharField(max_length=150, null=True)),
        migrations.RunPython(copy_login_names, migrations.RunPython.noop),
        migrations.AlterField(model_name="membership", name="login_name", field=models.CharField(max_length=150)),
        migrations.AddConstraint(model_name="membership", constraint=models.UniqueConstraint(fields=("business", "login_name"), name="unique_business_login")),
    ]
