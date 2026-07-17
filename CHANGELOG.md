# Changelog

## [0.1.0] - 2026-07-16

### Added
- `BuildStore` — SQLite-backed CRUD for builds
- `ShareCode` — gzip+Base64 encode/decode for sharing builds
- Favorites system with `set_favorite()` and `list_builds(favorite_only=True)`
- Reviews with ratings (1-5) and comments
- Search by build name
- Context manager support
- 16 tests passing
