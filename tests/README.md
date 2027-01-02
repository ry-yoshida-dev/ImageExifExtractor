# tests

## Overview

Pytest suite for `image_exif_extractor`. Fixtures in `conftest.py` write small images with Pillow, so no binary test data is committed.

## Components

| Component | Description |
|-----------|-------------|
| [conftest.py](./conftest.py) | Fixtures writing a JPEG with base, Exif and GPS tags, and a PNG without Exif |
| [test_extractor.py](./test_extractor.py) | Extraction, directory selection, `MakerNote` handling and input validation |
| [test_metadata.py](./test_metadata.py) | Lookups, interpreted fields and JSON export of `ExifMetadata` |
| [test_normalizer.py](./test_normalizer.py) | Normalization of raw Pillow values |
| [test_datetime_parser.py](./test_datetime_parser.py) | Parsing of Exif date-time, offset and sub-second tags |
| [test_orientation.py](./test_orientation.py) | Rotation and mirroring of each `Orientation` |
| [test_print_exif_json.py](./test_print_exif_json.py) | JSON output, unreadable files and argument validation of `utils/print_exif_json.py` |
| [test_altitude_reference.py](./test_altitude_reference.py) | Parsing of `GPSAltitudeRef` values |
| [test_json_converter.py](./test_json_converter.py) | Conversion of normalized values into JSON values |
| [test_heif_support.py](./test_heif_support.py) | Registration of the optional HEIF opener, and the error when the plugin is absent |
| [test_export_exif_csv.py](./test_export_exif_csv.py) | CSV export of a directory by `utils/export_exif_csv.py` |
| [test_gps_bearing.py](./test_gps_bearing.py) | Reading of GPS directions and their north reference into a `Bearing` |
| [test_xmp.py](./test_xmp.py) | Property lookups of `XmpPacket` and the `DroneAttitude` and `RtkAccuracy` read from DJI XMP |
| [test_exif_writer.py](./test_exif_writer.py) | Lossless writing of location, direction and time of capture into JPEG files, and the files it refuses |
| [test_jpeg_file.py](./test_jpeg_file.py) | Splitting of JPEG headers into `JpegSegment`s, broken headers and the place of the Exif segment |
| [test_tiff_block.py](./test_tiff_block.py) | Reading and appending of TIFF directories and entries in `TiffBlock`, and the blocks it rejects |

## Examples

```bash
uv run pytest
```
