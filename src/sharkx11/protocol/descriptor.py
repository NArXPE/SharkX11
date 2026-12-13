"""Minimal HID report descriptor parser.

Only what the X11 needs: the feature report lengths (varies between receivers)
and a check for a usage page. This avoids hard-coding 64-byte buffers.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Descriptor:
    feature_sizes: dict[int, int] = field(default_factory=dict)
    usage_pages: set[int] = field(default_factory=set)
    report_ids: set[int] = field(default_factory=set)

    def collection_has_usage_page(self, page: int) -> bool:
        return page in self.usage_pages


def parse(descriptor: bytes) -> Descriptor:
    result = Descriptor()
    usage_page = 0
    report_id = 0
    report_count = 0
    report_size = 0
    usage = 0
    i = 0
    n = len(descriptor)
    while i < n:
        prefix = descriptor[i]
        i += 1
        if prefix == 0xFE:  # long item
            if i + 1 >= n:
                break
            size = descriptor[i]
            i += 2 + size
            continue
        size = (0, 1, 2, 4)[prefix & 0x03]
        item_type = (prefix >> 2) & 0x03
        tag = (prefix >> 4) & 0x0F
        if i + size > n:
            break
        value = int.from_bytes(descriptor[i:i + size], "little") if size else 0
        i += size

        if item_type == 0:  # main
            if tag == 0x0A:  # collection
                page = usage_page
                if usage == 0:
                    page = usage_page
                result.usage_pages.add(page)
            elif tag == 0x08:  # input
                pass
            elif tag == 0x09:  # output
                pass
            elif tag == 0x0B:  # feature
                if report_id:
                    result.report_ids.add(report_id)
                    bits = report_count * report_size
                    result.feature_sizes[report_id] = 1 + (bits + 7) // 8
            elif tag == 0x0C:  # end collection
                pass
        elif item_type == 1:  # global
            if tag == 0x00:
                usage_page = value
            elif tag == 0x07:
                report_size = value
            elif tag == 0x08:
                report_id = value
                result.report_ids.add(value)
            elif tag == 0x09:
                report_count = value
        elif item_type == 2:  # local
            if tag == 0x00:
                usage = value
            elif tag in (0x01, 0x02):
                pass  # usage minimum/maximum are not needed for report lengths
    return result


def feature_sizes(descriptor: bytes) -> dict[int, int]:
    return parse(descriptor).feature_sizes


def has_usage_page(descriptor: bytes, page: int) -> bool:
    return page in parse(descriptor).usage_pages


def has_settings_collection(descriptor: bytes) -> bool:
    """True for the vendor collection holding the settings feature reports."""
    return has_usage_page(descriptor, 0x0B)
