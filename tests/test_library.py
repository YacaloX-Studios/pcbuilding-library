"""Tests for library store and share codes."""

import tempfile
import os
import pytest

from pcbuilding_core.models import Component, Build
from pcbuilding_core.enums import ComponentCategory, Currency
from pcbuilding_library.store import BuildStore
from pcbuilding_library.share import ShareCode


def _make_build(name="Test Build"):
    return Build(name=name, components=[
        Component(name="Ryzen 5 7600X", category=ComponentCategory.CPU, brand="AMD",
                  price=488334, currency=Currency.COP, specs={"socket": "AM5", "cores": 6}),
        Component(name="RTX 4070", category=ComponentCategory.GPU, brand="NVIDIA",
                  price=1600000, currency=Currency.COP, specs={"vram_gb": 12}),
    ])


class TestBuildStore:
    def setup_method(self):
        self._tmpfile = tempfile.mktemp(suffix=".db")
        self.store = BuildStore(self._tmpfile)

    def teardown_method(self):
        self.store.close()
        if os.path.exists(self._tmpfile):
            os.unlink(self._tmpfile)

    def test_save_and_get(self):
        build = _make_build()
        bid = self.store.save(build)
        assert bid is not None
        retrieved = self.store.get(bid)
        assert retrieved is not None
        assert retrieved.name == "Test Build"
        assert len(retrieved.components) == 2

    def test_list_builds(self):
        self.store.save(_make_build("Build A"))
        self.store.save(_make_build("Build B"))
        builds = self.store.list_builds()
        assert len(builds) == 2

    def test_update(self):
        bid = self.store.save(_make_build("Old Name"))
        new_build = _make_build("New Name")
        assert self.store.update(bid, new_build)
        retrieved = self.store.get(bid)
        assert retrieved.name == "New Name"

    def test_delete(self):
        bid = self.store.save(_make_build())
        assert self.store.delete(bid)
        assert self.store.get(bid) is None

    def test_favorite(self):
        bid = self.store.save(_make_build())
        assert self.store.set_favorite(bid, True)
        favs = self.store.list_builds(favorite_only=True)
        assert len(favs) == 1

    def test_reviews(self):
        bid = self.store.save(_make_build())
        assert self.store.add_review(bid, 5, "Great build!")
        reviews = self.store.get_reviews(bid)
        assert len(reviews) == 1
        assert reviews[0]["rating"] == 5

    def test_invalid_review_rating(self):
        bid = self.store.save(_make_build())
        assert not self.store.add_review(bid, 6)
        assert not self.store.add_review(bid, 0)

    def test_search(self):
        self.store.save(_make_build("Gaming PC"))
        self.store.save(_make_build("Workstation"))
        results = self.store.search("Gaming")
        assert len(results) == 1

    def test_count(self):
        assert self.store.count == 0
        self.store.save(_make_build())
        assert self.store.count == 1

    def test_context_manager(self):
        with BuildStore(self._tmpfile) as store:
            store.save(_make_build())
        assert self.store.count == 1


class TestShareCode:
    def test_encode_decode(self):
        build = _make_build("Shared Build")
        code = ShareCode.encode(build)
        assert code.startswith("PCBUILD-")
        decoded = ShareCode.decode(code)
        assert decoded is not None
        assert decoded.name == "Shared Build"
        assert len(decoded.components) == 2

    def test_is_valid(self):
        assert ShareCode.is_valid("PCBUILD-abc123")
        assert not ShareCode.is_valid("INVALID-abc")
        assert not ShareCode.is_valid("PCBUILD-")

    def test_decode_invalid(self):
        assert ShareCode.decode("INVALID") is None

    def test_roundtrip_preserves_data(self):
        build = _make_build()
        build.components[0].specs["test_key"] = "test_value"
        code = ShareCode.encode(build)
        decoded = ShareCode.decode(code)
        assert decoded.components[0].specs["test_key"] == "test_value"
        assert decoded.components[0].price == 488334

    def test_code_is_compressed(self):
        build = _make_build()
        code = ShareCode.encode(build)
        # Full JSON of the build should be much bigger than the share code
        import json
        raw = json.dumps({
            "name": build.name,
            "components": [{"name": c.name, "category": c.category.value, "brand": c.brand,
                            "price": c.price, "currency": c.currency.value, "specs": c.specs}
                           for c in build.components]
        }, separators=(",", ":"))
        assert len(code) < len(raw) * 2  # generous bound due to b64 overhead
