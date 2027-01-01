import struct
from typing import Final

import pytest

from image_exif_extractor.writing import JpegFile, JpegSegment, TiffBlock

START_OF_IMAGE: Final[bytes] = b"\xff\xd8"
JFIF: Final[bytes] = b"\xff\xe0" + struct.pack(">H", 7) + b"JFIF\x00"
COMMENT: Final[bytes] = b"\xff\xfe" + struct.pack(">H", 6) + b"note"
SCAN: Final[bytes] = b"\xff\xda\x00\x02\x01\x02\xff\xd9trailing"


class TestJpegFile:
    def test_splits_segments_from_everything_after_the_scan_marker(self) -> None:
        data = START_OF_IMAGE + JFIF + COMMENT + SCAN

        jpeg = JpegFile.parse(data)

        assert jpeg.segments == (JpegSegment(0xE0, b"JFIF\x00"), JpegSegment(0xFE, b"note"))
        assert jpeg.image_data == SCAN
        assert jpeg.to_bytes() == data

    def test_keeps_markers_without_a_length(self) -> None:
        data = START_OF_IMAGE + b"\xff\x01" + COMMENT + SCAN

        jpeg = JpegFile.parse(data)

        assert [segment.marker for segment in jpeg.segments] == [0x01, 0xFE]
        assert jpeg.to_bytes() == data

    @pytest.mark.parametrize("fill_count", [1, 2])
    def test_skips_fill_bytes_before_a_marker(self, fill_count: int) -> None:
        jpeg = JpegFile.parse(START_OF_IMAGE + b"\xff" * fill_count + COMMENT + SCAN)

        assert jpeg.to_bytes() == START_OF_IMAGE + COMMENT + SCAN

    def test_keeps_an_empty_segment(self) -> None:
        data = START_OF_IMAGE + b"\xff\xfe\x00\x02" + SCAN

        assert JpegFile.parse(data).segments == (JpegSegment(0xFE, b""),)

    @pytest.mark.parametrize(
        ("rest", "message"),
        [
            (b"", "marker"),
            (b"\xff", "marker"),
            (b"\x00\x00" + SCAN, "marker"),
            (COMMENT, "marker"),
            (b"\xff\xff", "truncated"),
            (COMMENT + b"\xff\xff\xff", "truncated"),
            (b"\xff\xfe\x00", "truncated"),
            (COMMENT[:-1], "length"),
            (b"\xff\xfe\x00\x01" + SCAN, "length"),
            (COMMENT + b"\xff\xd9", "before any image data"),
        ],
    )
    def test_rejects_broken_headers(self, rest: bytes, message: str) -> None:
        with pytest.raises(ValueError, match=message):
            JpegFile.parse(START_OF_IMAGE + rest)

    def test_adds_exif_after_the_jfif_segment(self) -> None:
        tiff = TiffBlock.empty().to_bytes()

        with_jfif = JpegFile.parse(START_OF_IMAGE + JFIF + COMMENT + SCAN).with_exif_tiff(tiff)
        bare = JpegFile.parse(START_OF_IMAGE + SCAN).with_exif_tiff(tiff)

        assert [segment.marker for segment in with_jfif.segments] == [0xE0, 0xE1, 0xFE]
        assert with_jfif.exif_tiff == tiff
        assert bare.exif_tiff == tiff

    def test_replaces_exif_in_its_place(self) -> None:
        xmp = JpegSegment(0xE1, b"http://ns.adobe.com/xap/1.0/\x00<x/>")
        old = JpegSegment.exif(b"old")
        jpeg = JpegFile(segments=(xmp, old, JpegSegment(0xFE, b"note")), image_data=SCAN)

        assert jpeg.with_exif_tiff(b"new").segments == (
            xmp,
            JpegSegment.exif(b"new"),
            JpegSegment(0xFE, b"note"),
        )


class TestJpegSegment:
    def test_payload_is_limited_by_the_length_field(self) -> None:
        largest = JpegSegment(0xFE, bytes(65533))

        assert largest.to_bytes()[:4] == b"\xff\xfe\xff\xff"
        with pytest.raises(ValueError, match="65534 bytes"):
            JpegSegment(0xFE, bytes(65534))

    @pytest.mark.parametrize(
        "segment", [JpegSegment(0xE1, b"http://ns"), JpegSegment(0xE2, b"Exif\x00\x00")]
    )
    def test_other_segments_hold_no_exif(self, segment: JpegSegment) -> None:
        assert not segment.is_exif
        with pytest.raises(ValueError, match="no Exif"):
            _ = segment.exif_tiff
