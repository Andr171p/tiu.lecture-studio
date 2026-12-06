from authoring.presentation.spec import PresentationSpec, SlideSpec
from common.exceptions import ConflictError


def apply_slide_patch(
    spec: PresentationSpec,
    *,
    slide_id: str,
    expected_version: int,
    patch: SlideSpec,
) -> PresentationSpec:
    slides = []
    found = False
    for slide in spec.slides:
        if slide.id != slide_id:
            slides.append(slide)
            continue
        found = True
        if slide.version != expected_version:
            raise ConflictError("Slide version mismatch")
        updated = patch.model_copy(update={"id": slide_id, "version": slide.version + 1})
        slides.append(updated)
    if not found:
        raise ConflictError("Slide not found")
    return spec.model_copy(update={"slides": slides})
