from pathlib import Path
import textwrap

from PIL import Image, ImageDraw, ImageFont

from authoring.presentation.spec import SlideSpec

_FONT_CANDIDATES = (
    Path(__file__).resolve().parents[3] / "resources" / "fonts" / "DejaVuSans.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("C:/Windows/Fonts/segoeui.ttf"),
)


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for candidate in _FONT_CANDIDATES:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def render_slide_png(
    *,
    slide: SlideSpec,
    output_path: Path,
    width: int = 1280,
    height: int = 720,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (width, height), color=(248, 250, 252))
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, width, 96), fill=(15, 76, 129))
    title_font = _load_font(36)
    body_font = _load_font(28)
    small_font = _load_font(22)

    title = (slide.title or "Слайд").strip()[:120]
    draw.text((48, 28), title, fill=(255, 255, 255), font=title_font)

    y = 140
    bullets = [item.strip() for item in slide.bullets if item and item.strip()]
    if not bullets and slide.speaker_notes:
        bullets = [slide.speaker_notes.strip()]
    if not bullets:
        bullets = [" "]

    for bullet in bullets[:8]:
        wrapped = textwrap.wrap(bullet, width=56) or [bullet[:56]]
        for index, line in enumerate(wrapped[:4]):
            prefix = "• " if index == 0 else "  "
            draw.text((56, y), f"{prefix}{line}", fill=(30, 41, 59), font=body_font)
            y += 40
        y += 12
        if y > height - 80:
            break

    draw.text((48, height - 48), "Lecture Studio", fill=(100, 116, 139), font=small_font)
    image.save(output_path, format="PNG")
    return output_path
