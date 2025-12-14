from celery import shared_task
from django.db import transaction

from apps.pipelines.models import (
    PipelineRun,
    PipelineRunStatus,
    PipelineStepRun,
    PipelineStepStatus,
    PipelineStepType,
)


@shared_task(name="pipelines.run.execute")
def execute_pipeline_run(run_id: str) -> None:
    """
    Eager-mode MVP executor: sequentially marks steps succeeded.

    Later we will move real work here (ingest/validate/infer/report, artifacts, retries, cancellation).
    """
    with transaction.atomic():
        run = PipelineRun.objects.select_for_update().get(id=run_id)  # type: ignore[attr-defined]
        if run.status == PipelineRunStatus.CANCELLED:
            return

        run.mark_running()
        run.save()

        steps = (run.pipeline_version.config_json or {}).get("steps", [])
        if not isinstance(steps, list):
            run.mark_finished(status=PipelineRunStatus.FAILED, error_summary="Invalid config_json.steps")
            run.save()
            return

        # Create step run rows (idempotent-ish: skip if already created)
        if not run.steps.exists():  # type: ignore[attr-defined]
            for idx, step in enumerate(steps):
                step_type = (step or {}).get("type")
                name = (step or {}).get("name") or ""
                PipelineStepRun.objects.create(
                    pipeline_run=run,
                    step_index=idx,
                    step_type=step_type if step_type in PipelineStepType.values else PipelineStepType.CUSTOM,
                    name=name,
                    status=PipelineStepStatus.QUEUED,
                )  # type: ignore[attr-defined]

        # Execute sequentially
        for step_run in run.steps.order_by("step_index").select_for_update():  # type: ignore[attr-defined]
            if run.status == PipelineRunStatus.CANCELLED:
                step_run.mark_finished(status=PipelineStepStatus.SKIPPED, error_detail="Cancelled")
                step_run.save()
                continue

            step_run.mark_running()
            step_run.save()

            # Dummy execution: mark succeeded
            step_run.output_ref = {"result": "ok"}
            step_run.mark_finished(status=PipelineStepStatus.SUCCEEDED)
            step_run.save()

        run.mark_finished(status=PipelineRunStatus.SUCCEEDED)
        run.save()


