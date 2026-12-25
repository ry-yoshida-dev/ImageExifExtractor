"""XMP metadata of images, such as the attitude of a drone's camera and its RTK accuracy."""

from .drone_attitude import DroneAttitude
from .drone_attitude_reader import DroneAttitudeReader
from .rtk_accuracy import RtkAccuracy
from .rtk_accuracy_reader import RtkAccuracyReader
from .xmp_packet import XmpPacket

__all__ = ["DroneAttitude", "DroneAttitudeReader", "RtkAccuracy", "RtkAccuracyReader", "XmpPacket"]
