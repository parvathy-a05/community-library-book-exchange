from django.db import migrations

CATEGORIES = [
    ("Textbooks", "textbooks", "bi-book"),
    ("Reference Manuals", "reference-manuals", "bi-journal-code"),
    ("Exam Guides", "exam-guides", "bi-pencil-square"),
    ("Study Notes", "study-notes", "bi-journal-text"),
    ("Research Papers", "research-papers", "bi-file-earmark-text"),
    ("Other", "other", "bi-collection"),
]


def add_categories(apps, schema_editor):
    Category = apps.get_model("books", "Category")
    for name, slug, icon in CATEGORIES:
        Category.objects.get_or_create(slug=slug, defaults={"name": name, "icon": icon})


def remove_categories(apps, schema_editor):
    apps.get_model("books", "Category").objects.filter(slug__in=[c[1] for c in CATEGORIES]).delete()


class Migration(migrations.Migration):
    dependencies = [("books", "0001_initial")]
    operations = [migrations.RunPython(add_categories, remove_categories)]
