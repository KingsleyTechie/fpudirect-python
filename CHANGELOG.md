# Changelog

All notable changes to this project are documented in this file. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-06

### Added
- Exception flags: `clear_flags`, `flags`, `sse_flags`, `x87_flags`,
  `error_raised`, `Flag`, `ERRORS`.
- Rounding control: `rounding` context manager, `rounding_mode`,
  `set_rounding_mode`, `RoundingMode`.
- Opaque correctly rounded operations: `add`, `sub`, `mul`, `div`, `sqrt`.
- `Interval`: outward-rounded interval arithmetic with operator overloading.
- x87 routines: `x87_sum`, `x87_variance`, `x87_sin`, `x87_sqrt`.
- 22 machine-code routines with SHA-256-pinned bytes, loaded write-xor-execute.
- VEX-encoded variants selected on AVX processors.
- Full type annotations (`py.typed`), examples, design notes, measured results
  and the frozen paper artifact.

## Roadmap

- AArch64 (FPCR/FPSR rounding and flags; no extended precision).
- macOS x86-64 and Windows x64.
- Optional NumPy integration: interval arrays and `errstate`-aware helpers.
- Publication to PyPI.

[Unreleased]: https://github.com/KingsleyTechie/fpudirect-python/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/KingsleyTechie/fpudirect-python/releases/tag/v1.0.0
