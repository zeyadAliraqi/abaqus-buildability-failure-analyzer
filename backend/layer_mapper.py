from __future__ import annotations

from typing import Any


def map_failure_layer(parsed_files: list[dict[str, Any]], failure_step: int | None) -> tuple[int | None, float | None]:
    """
    First MVP heuristic mapper:
    - Prefer explicit `layer` and `height` columns from CSV.
    - Fall back to failure_step as layer index.
    - Use a default 0.3 m layer height for height estimation.
    """

    layer_candidates = [parsed.get("layer") for parsed in parsed_files if parsed.get("layer")]
    height_candidates = [parsed.get("height") for parsed in parsed_files if parsed.get("height")]

    if layer_candidates:
        layer = int(max(layer_candidates))
        if height_candidates:
            return layer, float(max(height_candidates))
        return layer, round(layer * 0.3, 3)

    if failure_step is None:
        return None, None

    layer = int(failure_step)
    return layer, round(layer * 0.3, 3)
