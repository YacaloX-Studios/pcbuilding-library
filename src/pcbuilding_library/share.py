"""Share codes — gzip-compressed Base64-encoded build data."""

from __future__ import annotations

import base64
import gzip
import json
from typing import Optional

from pcbuilding_core.models.build import Build
from pcbuilding_core.models.component import Component
from pcbuilding_core.enums.categories import ComponentCategory
from pcbuilding_core.enums.currency import Currency
from pcbuilding_library.store import BuildStore


class ShareCode:
    """Generates and decodes shareable build codes."""

    PREFIX = "PCBUILD"

    @staticmethod
    def encode(build: Build) -> str:
        """Encode a build to a share code."""
        data = {
            "v": 1,
            "name": build.name,
            "c": [
                {
                    "n": c.name,
                    "cat": c.category.value,
                    "b": c.brand,
                    "p": c.price,
                    "cu": c.currency.value,
                    "s": c.specs,
                }
                for c in build.components
            ],
        }
        json_bytes = json.dumps(data, separators=(",", ":")).encode("utf-8")
        compressed = gzip.compress(json_bytes)
        b64 = base64.urlsafe_b64encode(compressed).decode("ascii")
        return f"{ShareCode.PREFIX}-{b64}"

    @staticmethod
    def decode(code: str) -> Optional[Build]:
        """Decode a share code to a Build."""
        if not code.startswith(f"{ShareCode.PREFIX}-"):
            return None
        try:
            b64 = code[len(ShareCode.PREFIX) + 1:]
            compressed = base64.urlsafe_b64decode(b64)
            json_bytes = gzip.decompress(compressed)
            data = json.loads(json_bytes)
            components = []
            for c in data.get("c", []):
                components.append(Component(
                    name=c["n"],
                    category=ComponentCategory.from_string(c.get("cat", "Other")),
                    brand=c.get("b", ""),
                    price=c.get("p"),
                    currency=Currency(c.get("cu", "COP")),
                    specs=c.get("s", {}),
                ))
            return Build(name=data.get("name", "Shared Build"), components=components)
        except Exception:
            return None

    @staticmethod
    def is_valid(code: str) -> bool:
        """Check if a share code looks valid."""
        return code.startswith(f"{ShareCode.PREFIX}-") and len(code) > len(ShareCode.PREFIX) + 2
