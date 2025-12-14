import json
import urllib.request
from pathlib import Path

from celery import shared_task
from django.db import transaction
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError

from apps.assets.models import DatasetValidationStatus, DatasetVersion


def _load_json_payload_from_source_ref(source_ref: str) -> object:
    """
    Minimal loader for MVP:
    - if source_ref looks like http(s) URL, fetch JSON
    - else treat as local filesystem path
    """
    source_ref = (source_ref or "").strip()
    if not source_ref:
        raise ValueError("source_ref is empty")

    if source_ref.startswith("http://") or source_ref.startswith("https://"):
        with urllib.request.urlopen(source_ref, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
        return json.loads(raw)

    p = Path(source_ref)
    raw = p.read_text(encoding="utf-8")
    return json.loads(raw)


@shared_task(name="assets.dataset_version.validate")
def validate_dataset_version(version_id: str) -> None:
    """
    Validates DatasetVersion source JSON against DatasetVersion.schema_json using jsonschema.
    Updates validation_status and validation_report.
    """
    with transaction.atomic():
        dv = DatasetVersion.objects.select_for_update().get(id=version_id)  # type: ignore[attr-defined]

        schema = dv.schema_json or {}
        if not isinstance(schema, dict) or not schema:
            dv.validation_status = DatasetValidationStatus.INVALID
            dv.validation_report = {"error": "schema_json is empty or not an object"}
            dv.save()
            return

        try:
            payload = _load_json_payload_from_source_ref(dv.source_ref)
        except Exception as e:
            dv.validation_status = DatasetValidationStatus.INVALID
            dv.validation_report = {"error": "failed_to_load_source", "detail": str(e)}
            dv.save()
            return

        try:
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema).validate(payload)
        except SchemaError as e:
            dv.validation_status = DatasetValidationStatus.INVALID
            dv.validation_report = {"error": "invalid_schema", "detail": str(e)}
            dv.save()
            return
        except ValidationError as e:
            dv.validation_status = DatasetValidationStatus.INVALID
            dv.validation_report = {
                "error": "validation_failed",
                "message": e.message,
                "path": list(e.path),
                "schema_path": list(e.schema_path),
            }
            dv.save()
            return

        dv.validation_status = DatasetValidationStatus.VALID
        dv.validation_report = {"ok": True}
        dv.save()


