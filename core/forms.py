from django import forms


def _add_classes(widget, *classes):
    existing = widget.attrs.get("class", "").split()
    for css in classes:
        if css and css not in existing:
            existing.append(css)
    widget.attrs["class"] = " ".join(existing)


class BootstrapFormMixin:
    """Adds Bootstrap 5 CSS classes to every widget and marks invalid fields.

    Safe to call repeatedly (classes are never duplicated) and never forces
    validation to run early.
    """

    def _style_fields(self):
        errors = getattr(self, "_errors", None) or {}
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, (forms.Select, forms.SelectMultiple)):
                _add_classes(widget, "form-select")
            elif isinstance(widget, forms.CheckboxInput):
                _add_classes(widget, "form-check-input")
            else:
                _add_classes(widget, "form-control")
            if self.is_bound and name in errors:
                _add_classes(widget, "is-invalid")

    def is_valid(self):
        valid = super().is_valid()
        self._style_fields()
        return valid

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
