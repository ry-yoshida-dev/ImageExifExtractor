from datetime import datetime, timedelta, timezone

import pytest

from image_exif_extractor.exif.summaries import ExifDateTimeParser
from image_exif_extractor.exif.tags import ExifValue


class TestExifDateTimeParser:
    def test_parses_naive_date_time(self) -> None:
        parsed = ExifDateTimeParser.parse("2024:05:01 12:34:56", None, None)

        assert parsed == datetime(2024, 5, 1, 12, 34, 56)

    def test_combines_offset_and_subsecond(self) -> None:
        parsed = ExifDateTimeParser.parse("2024:05:01 12:34:56", "-05:30", "1234567")

        assert parsed == datetime(
            2024, 5, 1, 12, 34, 56, 123456, tzinfo=timezone(-timedelta(hours=5, minutes=30))
        )

    @pytest.mark.parametrize("offset_text", ["   :  ", ""])
    def test_treats_unknown_offset_as_naive(self, offset_text: str) -> None:
        parsed = ExifDateTimeParser.parse("2024:05:01 12:34:56", offset_text, None)

        assert parsed == datetime(2024, 5, 1, 12, 34, 56)

    @pytest.mark.parametrize("text", ["0000:00:00 00:00:00", "    :  :     :  :  "])
    def test_treats_unknown_as_absent(self, text: str) -> None:
        assert ExifDateTimeParser.parse(text, None, None) is None

    @pytest.mark.parametrize("offset", ["JST", "+25:00", b"+09:00", 9])
    def test_drops_only_an_unreadable_offset(self, offset: ExifValue) -> None:
        parsed = ExifDateTimeParser.parse("2024:05:01 12:34:56", offset, "25")

        assert parsed == datetime(2024, 5, 1, 12, 34, 56, 250000)

    @pytest.mark.parametrize("subsecond", ["1a", "", "²", b"25", 25])
    def test_drops_only_an_unreadable_subsecond(self, subsecond: ExifValue) -> None:
        parsed = ExifDateTimeParser.parse("2024:05:01 12:34:56", "+09:00", subsecond)

        assert parsed == datetime(2024, 5, 1, 12, 34, 56, tzinfo=timezone(timedelta(hours=9)))

    def test_rejects_malformed_date_time(self) -> None:
        with pytest.raises(ValueError):
            ExifDateTimeParser.parse("2024-05-01 12:34:56", None, None)
