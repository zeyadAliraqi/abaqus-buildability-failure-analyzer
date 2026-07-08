from __future__ import annotations

def map_failure_layer_and_height(
    failure_step: int | None,
    step_to_layer_relation: bool,
    layer_height_mm: float | None,
    total_height_mm: float | None,
    number_of_layers: int | None,
) -> tuple[int | None, float | None]:
    """
    Failure geometry is only derived when user confirms step-to-layer relation.
    No synthetic default heights are used.
    """
    if not step_to_layer_relation or failure_step is None:
        return None, None

    failure_layer = int(failure_step)
    if number_of_layers is not None and number_of_layers > 0:
        failure_layer = min(failure_layer, number_of_layers)

    failure_height_mm: float | None = None
    if layer_height_mm is not None and layer_height_mm > 0:
        failure_height_mm = round(failure_layer * layer_height_mm, 3)
    elif (
        total_height_mm is not None
        and total_height_mm > 0
        and number_of_layers is not None
        and number_of_layers > 0
    ):
        failure_height_mm = round((failure_layer / number_of_layers) * total_height_mm, 3)

    if (
        failure_height_mm is not None
        and total_height_mm is not None
        and total_height_mm > 0
        and failure_height_mm > total_height_mm
    ):
        failure_height_mm = round(total_height_mm, 3)

    return failure_layer, failure_height_mm
