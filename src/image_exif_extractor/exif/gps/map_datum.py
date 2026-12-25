from __future__ import annotations

from dataclasses import dataclass

from geo_coordinate import GeodeticCrs


@dataclass(frozen=True)
class GpsMapDatum:
    """
    The geodetic datum the GPS directory says its coordinates are on (`GPSMapDatum`).

    Exif leaves the tag free text, recommending `WGS-84`; receivers and apps write it in
    several spellings, and Japanese writers sometimes `TOKYO` or a JGD datum.

    Attributes
    ----------
    text : str
        The recorded text, stripped of surrounding whitespace and never empty.
    """

    text: str

    def __post_init__(self) -> None:
        if not self.text or self.text != self.text.strip():
            raise ValueError(f"text must be non-empty and stripped: {self.text!r}")

    @property
    def geodetic_crs(self) -> GeodeticCrs | None:
        """
        Return the datum the text names, ignoring case, spaces, hyphens and underscores.

        Returns
        -------
        GeodeticCrs | None
            WGS 84 for `WGS-84` and its spellings, the Tokyo Datum for `TOKYO`, JGD2000
            or JGD2011 for their names, and None for any other text.
        """
        key = "".join(character for character in self.text.upper() if character.isalnum())
        match key:
            case "WGS84":
                return GeodeticCrs.WGS84
            case "TOKYO" | "TOKYODATUM":
                return GeodeticCrs.TOKYO
            case "JGD2000":
                return GeodeticCrs.JGD2000
            case "JGD2011":
                return GeodeticCrs.JGD2011
            case _:
                return None
