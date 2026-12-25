from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from units import Length

FIXED_FLAG: Final[int] = 50


@dataclass(frozen=True)
class RtkAccuracy:
    """
    How accurately an RTK drone positioned a photo, as its XMP records.

    DJI aircraft with an RTK module record the standard deviations of the position they
    wrote to the photo, the same figures as the north, east and up columns of their
    `.MRK` files, and the status of the solution.

    Attributes
    ----------
    north_sigma : Length
        The standard deviation of the latitude, as a distance to the north.
    east_sigma : Length
        The standard deviation of the longitude, as a distance to the east.
    height_sigma : Length
        The standard deviation of the height.
    flag : int | None
        The status of the solution as DJI codes it: 50 fixed, 34 float, 16 single point,
        0 none; None when not recorded.
    """

    north_sigma: Length
    east_sigma: Length
    height_sigma: Length
    flag: int | None

    @property
    def is_fixed(self) -> bool:
        """
        Return whether the RTK solution had its ambiguities fixed.

        Returns
        -------
        bool
            True only for the flag 50, the only status DJI recommends for mapping.
        """
        return self.flag == FIXED_FLAG
