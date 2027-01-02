import struct

import pytest

from image_exif_extractor.writing import (
    ByteOrder,
    TiffBlock,
    TiffDirectory,
    TiffEntry,
    TiffFieldType,
)


class TestTiffBlock:
    @pytest.mark.parametrize(
        ("byte_order", "expected"),
        [
            (ByteOrder.BIG_ENDIAN, b"MM\x00\x2a\x00\x00\x00\x08" + bytes(6)),
            (ByteOrder.LITTLE_ENDIAN, b"II\x2a\x00\x08\x00\x00\x00" + bytes(6)),
        ],
    )
    def test_empty_block_holds_a_header_and_an_empty_directory(
        self, byte_order: ByteOrder, expected: bytes
    ) -> None:
        block = TiffBlock.empty(byte_order)

        assert block.to_bytes() == expected
        assert block.read_directory(block.ifd0_offset) == TiffDirectory(entries=())

    @pytest.mark.parametrize(
        ("data", "message"),
        [
            (b"MM\x00\x2a\x00\x00\x00", "shorter"),
            (b"XX\x00\x2a\x00\x00\x00\x08", "byte order"),
            (b"MM\x2a\x00\x00\x00\x00\x08", "header"),
        ],
    )
    def test_rejects_invalid_headers(self, data: bytes, message: str) -> None:
        with pytest.raises(ValueError, match=message):
            TiffBlock(data)

    def test_short_values_are_stored_in_the_entry_and_longer_ones_at_an_even_offset(self) -> None:
        block = TiffBlock.empty()

        short = block.text_entry(1, "abc")
        odd = block.text_entry(2, "abcd")
        following = block.rational_entry(3, ((1, 2),))

        assert short == TiffEntry(1, 2, 4, b"abc\x00")
        assert odd == TiffEntry(2, 2, 5, struct.pack(">I", 14))
        assert following == TiffEntry(3, 5, 1, struct.pack(">I", 20))
        assert block.to_bytes()[14:] == b"abcd\x00\x00" + struct.pack(">II", 1, 2)

    @pytest.mark.parametrize("value", [(1 << 32, 1), (1, 1 << 32), (-1, 1), (1, -1)])
    def test_rejects_rationals_beyond_32_bits_leaving_the_block_as_it_was(
        self, value: tuple[int, int]
    ) -> None:
        block = TiffBlock.empty()

        with pytest.raises(ValueError, match="32 bits"):
            block.rational_entry(3, ((1, 2), value))

        assert block.to_bytes() == TiffBlock.empty().to_bytes()

    def test_appended_directory_is_read_back(self) -> None:
        block = TiffBlock.empty(ByteOrder.LITTLE_ENDIAN)
        directory = TiffDirectory(
            entries=(
                block.bytes_entry(1, (2, 3)),
                block.entry(5, TiffFieldType.SHORT, 1, b"\x07\x00"),
                block.pointer_entry(9, 1234),
            ),
            next_offset=77,
        )

        offset = block.append_directory(directory)

        assert [entry.field_type for entry in directory.entries] == [1, 3, 4]

        assert block.read_directory(offset) == directory
        assert block.pointer_of(directory, 9) == 1234
        assert block.pointer_of(directory, 8) is None

    def test_reads_unsorted_directories_keeping_the_last_of_a_repeated_tag(self) -> None:
        entries = ((9, 1), (4, 2), (9, 3))
        stored = b"".join(struct.pack(">HHII", tag, 4, 1, value) for tag, value in entries)
        block = TiffBlock(
            struct.pack(">2sHIH", b"MM", 42, 8, len(entries)) + stored + struct.pack(">I", 0)
        )

        directory = block.read_directory(8)

        assert [entry.tag for entry in directory.entries] == [4, 9]
        assert block.pointer_of(directory, 9) == 3

    def test_rejects_directories_outside_the_block(self) -> None:
        block = TiffBlock(b"MM\x00\x2a\x00\x00\x00\x08" + b"\x00\x01" + bytes(15))

        with pytest.raises(ValueError, match="past the end"):
            block.read_directory(8)
        for offset in (-1, 24, 1000):
            with pytest.raises(ValueError, match="outside"):
                block.read_directory(offset)


class TestTiffDirectory:
    def test_sets_and_removes_entries_in_tag_order(self) -> None:
        first, second, replaced = (
            TiffEntry(tag, 4, 1, bytes((0, 0, 0, value))) for tag, value in ((1, 1), (2, 2), (1, 3))
        )
        directory = TiffDirectory(entries=(), next_offset=5).with_entry(second).with_entry(first)

        assert directory == TiffDirectory(entries=(first, second), next_offset=5)
        assert directory.with_entry(replaced).entries == (replaced, second)
        assert directory.without(1, 7) == TiffDirectory(entries=(second,), next_offset=5)

    @pytest.mark.parametrize("tags", [(2, 1), (1, 1)])
    def test_rejects_unsorted_or_repeated_tags(self, tags: tuple[int, int]) -> None:
        with pytest.raises(ValueError, match="sorted"):
            TiffDirectory(entries=tuple(TiffEntry(tag, 4, 1, bytes(4)) for tag in tags))


class TestTiffEntry:
    @pytest.mark.parametrize(
        ("tag", "field_type", "count", "value_field"),
        [
            (1, 1, 1, bytes(3)),
            (1, 1, 1, bytes(5)),
            (-1, 1, 1, bytes(4)),
            (0x10000, 1, 1, bytes(4)),
            (1, -1, 1, bytes(4)),
            (1, 0x10000, 1, bytes(4)),
            (1, 1, -1, bytes(4)),
            (1, 1, 1 << 32, bytes(4)),
        ],
    )
    def test_rejects_what_the_entry_cannot_store(
        self, tag: int, field_type: int, count: int, value_field: bytes
    ) -> None:
        with pytest.raises(ValueError):
            TiffEntry(tag, field_type, count, value_field)
