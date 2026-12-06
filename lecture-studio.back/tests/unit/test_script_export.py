from authoring.presentation.spec import PresentationSpec, SlideSpec
from infra.office.script_export import export_script_markdown


def test_export_script_markdown_includes_slides_and_spoken_text() -> None:
    spec = PresentationSpec(
        project_id="p1",
        slides=[
            SlideSpec(
                id="s1",
                title="Введение",
                bullets=["Цель курса"],
                speaker_notes="Пауза после приветствия",
                spoken_text="Добро пожаловать на итоговую лекцию.",
            )
        ],
    )
    text = export_script_markdown(spec, title="Итог")
    assert "# Итог" in text
    assert "Слайд 1. Введение" in text
    assert "Добро пожаловать" in text
    assert "Пауза после приветствия" in text
