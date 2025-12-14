import hashlib
import json
from typing import Any


def compute_run_hash(
    *,
    pipeline_version_id: str,
    dataset_version_id: str | None,
    model_version_id: str | None,
    parameters_json: dict[str, Any] | None,
) -> str:
    params = parameters_json or {}
    canonical_params = json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    payload = {
        "pipeline_version_id": pipeline_version_id,
        "dataset_version_id": dataset_version_id,
        "model_version_id": model_version_id,
        "parameters_json": canonical_params,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


