# Contributing

Thank you for considering a contribution. fpudirect executes hand-written
machine code inside the Python process, so the bar for changes is deliberately high:
every change must be reviewable, tested and explained.

## Ground rules

- Open an issue before starting non-trivial work, so the design can be agreed first.
- Keep pull requests focused: one logical change per PR.
- All code must build with `pytest`, `ruff check`, `ruff format --check` and `mypy` and pass CI.
- New behaviour needs tests. Numerical claims need a test that checks them
  against exact arithmetic (`fractions.Fraction`), not against another floating point result.

## Changing or adding a machine-code routine

1. Edit or add `asm/<name>.asm`. Follow the existing style: SPDX header, a
   comment block stating the C signature, the ABI registers used, what is
   clobbered, and any accuracy caveat. Leaf functions only; use the red zone,
   never call out, never make system calls.
2. Run `python tools/build_kernels.py` (needs NASM 2.15 or later). Commit the regenerated
   `src/fpudirect/kernels.json` together with the `.asm` change. CI rebuilds the table
   and fails if they differ.
3. Register the ctypes signature in `_loader.SIGNATURES`.
4. If the routine touches XMM registers and is called per value, provide a
   VEX-encoded `avx_` twin (see `docs/design.md`, "SSE/AVX transitions").
5. Add tests, including the behaviour under every `RoundingMode`.

## Development setup

```bash
# Python 3.10+, NASM (only to change routines)
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pre-commit install            # optional: run ruff on every commit
pytest && ruff check . && ruff format --check . && mypy
python examples/bounded_clearance.py
```

## Commit messages

Use the imperative mood and explain *why* in the body when it is not obvious:

```
Make Interval safe to constant folding

Interval.point now rejects integers above 2**53 that float() would round,
because the rounded value would silently narrow the enclosure.
```

## Code of conduct

This project follows the [Code of Conduct](CODE_OF_CONDUCT.md).
