from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Final

QUALIFIED_NAME_PATTERN: Final[str] = r"[A-Za-z_][\w.-]*:[A-Za-z_][\w.-]*"
DECIMAL_PATTERN: Final[str] = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?"
PREFIX_PATTERN: Final[str] = r"[A-Za-z_][\w.-]*"
KNOWN_NAMESPACES: Final[dict[str, str]] = {"drone-dji": "http://www.dji.com/drone-dji/1.0/"}


@dataclass(frozen=True)
class XmpPacket:
    """
    The XMP metadata of an image, as the text of its packet.

    XMP is RDF written as XML, where a simple property is either an attribute of an
    `rdf:Description` or an element of its own. Vendors such as DJI record what Exif
    has no tag for, like the attitude of a drone's gimbal, as such properties, so
    they are looked up by their qualified name in either form. A prefix stands for
    its namespace: a property is also found under any other prefix the packet binds
    to the same namespace URI, the URI of a prefix in `KNOWN_NAMESPACES` when the
    packet does not declare it.

    Attributes
    ----------
    text
        The packet, from `<?xpacket begin` or `<x:xmpmeta` on.
    """

    text: str

    @classmethod
    def from_bytes(cls, data: bytes) -> XmpPacket:
        """
        Decode a packet, as Pillow and pillow-heif keep it in `Image.info["xmp"]`.

        Parameters
        ----------
        data : bytes
            The packet, in UTF-8 as XMP requires; invalid bytes are replaced.

        Returns
        -------
        XmpPacket
            The packet.
        """
        return cls(text=data.decode("utf-8", errors="replace"))

    def find_text(self, qualified_name: str) -> str | None:
        """
        Look up a simple property by its qualified name.

        Parameters
        ----------
        qualified_name : str
            The prefix and local name, such as `drone-dji:RelativeAltitude`; the
            property is also found under another prefix of the same namespace.

        Returns
        -------
        str | None
            The value without surrounding whitespace, or None when the property is
            absent or empty.

        Raises
        ------
        ValueError
            If `qualified_name` is not a prefix and a local name joined by a colon.
        """
        if re.fullmatch(QUALIFIED_NAME_PATTERN, qualified_name) is None:
            raise ValueError(f"Invalid qualified name: {qualified_name!r}")
        prefix, local_name = qualified_name.split(":", 1)
        for candidate in self._equivalent_prefixes(prefix):
            value = self._find_literal(f"{candidate}:{local_name}")
            if value is not None:
                return value
        return None

    def find_number(self, qualified_name: str) -> float | None:
        """
        Look up a numeric property by its qualified name.

        Parameters
        ----------
        qualified_name : str
            The prefix and local name, such as `drone-dji:GimbalPitchDegree`.

        Returns
        -------
        float | None
            The number, written in decimal with an optional sign and exponent, or None
            when the property is absent.

        Raises
        ------
        ValueError
            If the property is present but not a finite number.
        """
        text = self.find_text(qualified_name)
        if text is None:
            return None
        if re.fullmatch(DECIMAL_PATTERN, text) is None:
            raise ValueError(f"{qualified_name} is not a number: {text!r}")
        number = float(text)
        if not math.isfinite(number):
            raise ValueError(f"{qualified_name} is not finite: {text!r}")
        return number

    def _equivalent_prefixes(self, prefix: str) -> list[str]:
        """Return the prefix and the others the packet binds to its namespace."""
        declaration = re.search(
            rf"xmlns:{re.escape(prefix)}\s*=\s*([\"'])(.*?)\1", self.text, re.DOTALL
        )
        namespace = (
            declaration.group(2) if declaration is not None else KNOWN_NAMESPACES.get(prefix)
        )
        prefixes = [prefix]
        if namespace is None:
            return prefixes
        for binding in re.finditer(
            rf"xmlns:({PREFIX_PATTERN})\s*=\s*([\"']){re.escape(namespace)}\2", self.text
        ):
            if binding.group(1) not in prefixes:
                prefixes.append(binding.group(1))
        return prefixes

    def _find_literal(self, qualified_name: str) -> str | None:
        """Look up a property written with exactly this qualified name."""
        escaped = re.escape(qualified_name)
        attribute = re.search(rf"\s{escaped}\s*=\s*([\"'])(.*?)\1", self.text, re.DOTALL)
        element = re.search(rf"<{escaped}(?:\s[^>]*)?>([^<]*)</{escaped}>", self.text)
        match_value = (
            attribute.group(2)
            if attribute is not None
            else element.group(1)
            if element is not None
            else None
        )
        if match_value is None:
            return None
        return match_value.strip() or None
