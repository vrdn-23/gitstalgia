# Changelog

## [0.3.0](https://github.com/vrdn-23/gitstalgia/compare/v0.2.1...v0.3.0) (2026-12-19)


### ⚠ BREAKING CHANGES

* `paths = "files"` in gitstalgia.toml is no longer accepted; use "dirs" or "none".

### Bug Fixes

* cleanup and refactor; paths = "files" removed, usage errors exit 3, config typos are errors ([#4](https://github.com/vrdn-23/gitstalgia/issues/4)) ([9e67bcf](https://github.com/vrdn-23/gitstalgia/commit/9e67bcf10e4a9ba54a53ad632b981ea4eb29e746))
* git calls ignore GIT_DIR, GIT_INDEX_FILE and GIT_WORK_TREE inherited from a parent git process ([0cd2681](https://github.com/vrdn-23/gitstalgia/commit/0cd26814f078eefd43e545035d1b1363444f7673))

## [0.2.1](https://github.com/vrdn-23/gitstalgia/compare/v0.2.0...v0.2.1) (2026-12-19)


### Bug Fixes

* rhythm footer no longer wraps mid-phrase in monospace and condensed themes ([84ef710](https://github.com/vrdn-23/gitstalgia/commit/84ef710b827296a854c2ec92b617e346aeddc9b1))
