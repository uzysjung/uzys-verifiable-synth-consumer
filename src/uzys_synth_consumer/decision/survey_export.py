"""Survey-platform export for CBC experimental designs.

Converts the internal CBCDesign to formats that survey platforms
(Qualtrics, Google Forms, Typeform) can consume:

- **CSV**: one row per (task, profile), flat columns per attribute.
  Platform-agnostic; importable into any tool that reads tabular data.
- **JSON**: structured document with design metadata (D-efficiency,
  config, prior assumption) for programmatic import or archival.

The export is one-way: it serializes the design for fielding. The
internal :class:`CBCDesign` remains the single source of truth.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from uzys_synth_consumer.decision.cbc import CBCDesign

__all__ = [
    "CSV_COLUMNS",
    "design_to_csv",
    "design_to_json",
    "write_design_csv",
    "write_design_json",
]

CSV_COLUMNS: tuple[str, ...] = (
    "design_id",
    "task_id",
    "profile_idx",
    "monthly_price_krw",
    "content_library",
    "ads",
    "video_quality",
    "concurrent_streams",
    "offline_download",
)


def design_to_csv(design: CBCDesign) -> str:
    """Serialize a CBC design to CSV (one row per task-profile pair)."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(CSV_COLUMNS))
    writer.writeheader()
    for task in design.tasks:
        for idx, profile in enumerate(task.profiles, start=1):
            writer.writerow(
                {
                    "design_id": design.design_id,
                    "task_id": task.task_id,
                    "profile_idx": idx,
                    "monthly_price_krw": profile.monthly_price_krw,
                    "content_library": profile.content_library.value,
                    "ads": profile.ads.value,
                    "video_quality": profile.video_quality.value,
                    "concurrent_streams": profile.concurrent_streams.value,
                    "offline_download": profile.offline_download.value,
                }
            )
    return output.getvalue()


def design_to_json(design: CBCDesign) -> str:
    """Serialize a CBC design to a JSON document with metadata."""
    data = {
        "design_id": design.design_id,
        "d_efficiency": design.d_efficiency,
        "prior_assumption": design.prior_assumption,
        "config": design.config.model_dump(),
        "tasks": [
            {
                "task_id": task.task_id,
                "profiles": [p.model_dump() for p in task.profiles],
            }
            for task in design.tasks
        ],
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def write_design_csv(design: CBCDesign, path: Path) -> None:
    """Write the CSV to a file (UTF-8)."""
    path.write_text(design_to_csv(design), encoding="utf-8")


def write_design_json(design: CBCDesign, path: Path) -> None:
    """Write the JSON to a file (UTF-8)."""
    path.write_text(design_to_json(design), encoding="utf-8")
