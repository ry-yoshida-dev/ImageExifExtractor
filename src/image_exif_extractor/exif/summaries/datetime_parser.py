from datetime import datetime, tzinfo
from typing import ClassVar

from ..tags import ExifValue


class ExifDateTimeParser:
    """
    Parse the Exif `YYYY:MM:DD HH:MM:SS` date-time format.

    Exif stores the time zone offset and the sub-second fraction in separate
    tags, so both are combined into the parsed `datetime` when present. Either
    that cannot be read is left out, so that it does not take the time with it.
    """

    DATE_TIME_FORMAT: ClassVar[str] = "%Y:%m:%d %H:%M:%S"
    OFFSET_FORMAT: ClassVar[str] = "%z"
    MICROSECOND_DIGIT_COUNT: ClassVar[int] = 6

    @classmethod
    def parse(
        cls,
        date_time_text: str,
        offset: ExifValue | None,
        subsecond: ExifValue | None,
    ) -> datetime | None:
        """
        Parse one Exif date-time.

        Parameters
        ----------
        date_time_text : str
            The date-time, e.g. `2024:05:01 12:34:56`.
        offset : ExifValue | None
            The value of the tag of the offset from UTC, e.g. `+09:00`. The result is
            naive without it, or when it is malformed or marked unknown by blank fields
            such as `   :  `.
        subsecond : ExifValue | None
            The value of the tag of the fractional digits of the second, e.g. `123` for
            0.123 seconds. The result is of whole seconds without it or when it is
            malformed.

        Returns
        -------
        datetime | None
            The parsed date-time, or None when it is marked unknown by blank
            or all-zero fields as the Exif specification allows.

        Raises
        ------
        ValueError
            If the date-time does not follow the Exif format.
        """
        if not date_time_text.strip(" :0"):
            return None
        return datetime.strptime(date_time_text, cls.DATE_TIME_FORMAT).replace(
            microsecond=cls._read_microsecond(subsecond), tzinfo=cls._read_time_zone(offset)
        )

    @classmethod
    def _read_microsecond(cls, subsecond: ExifValue | None) -> int:
        match subsecond:
            case str() if subsecond.isdecimal():
                digits = subsecond[: cls.MICROSECOND_DIGIT_COUNT]
                return int(digits.ljust(cls.MICROSECOND_DIGIT_COUNT, "0"))
            case _:
                return 0

    @classmethod
    def _read_time_zone(cls, offset: ExifValue | None) -> tzinfo | None:
        if not isinstance(offset, str):
            return None
        try:
            return datetime.strptime(offset, cls.OFFSET_FORMAT).tzinfo
        except ValueError:
            return None
