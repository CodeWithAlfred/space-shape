from io import BytesIO

import pytest
from PIL import Image

from conftest import make_image
from space_shape_api.modules.media import imaging

VARIANTS = {"thumb": 320, "medium": 960, "large": 1920}


def _process(data: bytes, declared: str = "image/jpeg", **overrides):
    options = {"max_pixels": 50_000_000, "variants": VARIANTS} | overrides
    return imaging.process(data, declared, **options)


def test_variants_are_webp_and_never_enlarge():
    result = _process(make_image(1, (1200, 800)))
    sizes = {v.name: v.width for v in result.variants}
    assert sizes == {"thumb": 320, "medium": 960, "large": 1200}
    for variant in result.variants:
        assert Image.open(BytesIO(variant.data)).format == "WEBP"


def test_small_images_are_not_enlarged():
    result = _process(make_image(2, (300, 200)))
    assert {v.name: v.width for v in result.variants} == {"thumb": 300, "medium": 300, "large": 300}


def test_gps_and_other_metadata_are_stripped():
    original = Image.open(BytesIO(make_image(3, (800, 600))))
    exif = Image.Exif()
    exif[0x010F] = "Test Camera"
    exif[0x8825] = {1: "S", 2: (1.0, 17.0, 12.0), 3: "E", 4: (36.0, 49.0, 5.0)}  # GPS block
    buffer = BytesIO()
    original.save(buffer, "JPEG", exif=exif)
    with_gps = buffer.getvalue()
    assert Image.open(BytesIO(with_gps)).getexif().get_ifd(0x8825)  # the input really has GPS

    for variant in _process(with_gps).variants:
        out = Image.open(BytesIO(variant.data))
        assert len(out.getexif()) == 0
        assert not any(key in out.info for key in ("exif", "icc_profile", "xmp"))
        assert b"Test Camera" not in variant.data


def test_camera_rotation_is_applied_before_metadata_is_dropped():
    wide = Image.open(BytesIO(make_image(4, (800, 400))))
    exif = Image.Exif()
    exif[0x0112] = 6  # rotate 90 degrees clockwise to display
    buffer = BytesIO()
    wide.save(buffer, "JPEG", exif=exif)
    result = _process(buffer.getvalue())
    assert (result.width, result.height) == (400, 800)


@pytest.mark.parametrize(
    ("data", "declared", "reason"),
    [
        (b"this is not an image at all", "image/jpeg", "not_a_valid_image"),
        (make_image(5, fmt="PNG"), "image/jpeg", "file_type_mismatch"),
        (make_image(6)[:2000], "image/jpeg", "not_a_valid_image"),  # truncated file
        (
            make_image(5, fmt="GIF"),
            "image/jpeg",
            "file_type_mismatch",
        ),
    ],
)
def test_bad_files_are_rejected(data, declared, reason):
    with pytest.raises(imaging.ImageRejected) as caught:
        _process(data, declared)
    assert caught.value.reason == reason


def test_oversized_pixel_counts_are_rejected():
    with pytest.raises(imaging.ImageRejected) as caught:
        _process(make_image(7, (800, 600)), max_pixels=100_000)
    assert caught.value.reason == "image_too_large"


def test_perceptual_hash_matches_resized_copies_not_different_pictures():
    base = Image.open(BytesIO(make_image(8, (800, 600))))
    smaller = base.resize((400, 300))
    assert imaging.hamming(imaging.dhash(base), imaging.dhash(smaller)) <= 4
    other = Image.open(BytesIO(make_image(9, (800, 600))))
    assert imaging.hamming(imaging.dhash(base), imaging.dhash(other)) > 8
