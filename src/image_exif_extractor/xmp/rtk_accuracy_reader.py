from __future__ import annotations

from typing import Final

import numpy as np
from units import Length, LengthUnit

from .rtk_accuracy import RtkAccuracy
from .xmp_packet import XmpPacket

STANDARD_DEVIATION_LATITUDE: Final[str] = "drone-dji:RtkStdLat"
STANDARD_DEVIATION_LONGITUDE: Final[str] = "drone-dji:RtkStdLon"
STANDARD_DEVIATION_HEIGHT: Final[str] = "drone-dji:RtkStdHgt"
RTK_FLAG: Final[str] = "drone-dji:RtkFlag"


class RtkAccuracyReader:
    """
    Read the RTK accuracy of a photo from the XMP properties DJI defines.

    DJI RTK aircraft record `drone-dji:RtkStdLat`, `RtkStdLon` and `RtkStdHgt` as
    standard deviations in meters and `drone-dji:RtkFlag` as the status of the solution.
    A standard deviation of zero, which no solution has, means none was estimated.
    """

    @staticmethod
    def from_packet(packet: XmpPacket) -> RtkAccuracy | None:
        """
        Read the accuracy.

        Parameters
        ----------
        packet : XmpPacket
            The XMP of the photo.

        Returns
        -------
        RtkAccuracy | None
            The accuracy, or None when any of the three standard deviations is not
            recorded or is zero.

        Raises
        ------
        ValueError
            If a property is present but not a finite number, a standard deviation is
            negative, or the flag is not an integer.
        """
        north = packet.find_number(STANDARD_DEVIATION_LATITUDE)
        east = packet.find_number(STANDARD_DEVIATION_LONGITUDE)
        height = packet.find_number(STANDARD_DEVIATION_HEIGHT)
        if north is None or east is None or height is None:
            return None
        if min(north, east, height) < 0.0:
            raise ValueError(
                f"RTK standard deviations must not be negative: {north}, {east}, {height}"
            )
        if min(north, east, height) == 0.0:
            return None
        flag = packet.find_number(RTK_FLAG)
        if flag is not None and not flag.is_integer():
            raise ValueError(f"{RTK_FLAG} is not an integer: {flag}")
        return RtkAccuracy(
            north_sigma=Length(value=np.array([north]), unit=LengthUnit.M),
            east_sigma=Length(value=np.array([east]), unit=LengthUnit.M),
            height_sigma=Length(value=np.array([height]), unit=LengthUnit.M),
            flag=None if flag is None else int(flag),
        )
