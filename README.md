# pcbuilding-library

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

SQLite-backed build library with gzip+Base64 share codes.

## Installation

```bash
pip install -e ".[dev]"
```

## Usage

```python
from pcbuilding_library.store import BuildStore
from pcbuilding_library.share import ShareCode

# Save builds
with BuildStore() as store:
    bid = store.save(build)
    builds = store.list_builds()
    store.set_favorite(bid, True)
    store.add_review(bid, 5, "Excellent!")

# Share via code
code = ShareCode.encode(build)
shared = ShareCode.decode(code)
```

## License

MIT — YacaloX Studios 2025
