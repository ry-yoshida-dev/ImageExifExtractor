from __future__ import annotations

from enum import IntEnum

from ..tags import ExifValue


class AltitudeReference(IntEnum):
    """
    Exif `GPSAltitudeRef` tag, the side of sea level an altitude is measured on.

    Attributes
    ----------
    ABOVE_SEA_LEVEL
        Altitude above sea level.
    BELOW_SEA_LEVEL
        Altitude below sea level.
    POSITIVE_SEA_LEVEL
        Positive altitude, which Exif 3.0 states to be measured from sea level.
    NEGATIVE_SEA_LEVEL
        Negative altitude, which Exif 3.0 states to be measured from sea level.
    """

    ABOVE_SEA_LEVEL = 0
    BELOW_SEA_LEVEL = 1
    POSITIVE_SEA_LEVEL = 2
    NEGATIVE_SEA_LEVEL = 3

    @property
    def is_below_sea_level(self) -> bool:
        """
        Whether an altitude measured on this side lies below sea level.

        Returns
        -------
        bool
            True for `BELOW_SEA_LEVEL` and `NEGATIVE_SEA_LEVEL`.
        """
        match self:
            case AltitudeReference.ABOVE_SEA_LEVEL | AltitudeReference.POSITIVE_SEA_LEVEL:
                return False
            case AltitudeReference.BELOW_SEA_LEVEL | AltitudeReference.NEGATIVE_SEA_LEVEL:
                return True

    @classmethod
    def from_value(cls, value: ExifValue) -> AltitudeReference:
        """
        Interpret a raw `GPSAltitudeRef` value.

        The tag is a single byte, which Pillow decodes as either `int` or
        one-byte `bytes` depending on the writer.

        Parameters
        ----------
        value : ExifValue
            The tag value.

        Returns
        -------
        AltitudeReference
            The reference.

        Raises
        ------
        TypeError
            If the value is neither an integer nor a single byte.
        ValueError
            If the value is not one of 0 to 3.
        """
        match value:
            case int():
                return cls(value)
            case bytes() if len(value) == 1:
                return cls(value[0])
            case _:
                raise TypeError(
                    f"Tag GPSAltitudeRef holds {type(value).__name__}, expected a single byte"
                )
