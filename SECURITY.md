# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 1.0.x   | yes       |

## Threat model

fpudirect maps executable memory and runs native code inside the Python process. It is
designed so that:

- only the routines in `asm/`, whose bytes are pinned by SHA-256 digests in
  `kernels.json`, can be mapped; a mismatched digest aborts loading;
- the code page is written while read-write and then switched to
  read-execute with `mprotect`; it is never writable and executable at once;
- routines are leaf functions with no system calls, no stack frames beyond the
  red zone and no callbacks into Python;
- loading is lazy: nothing is mapped until a routine is first used.

fpudirect does **not** protect against an attacker who can already modify the
installed package, the interpreter or the process memory.

## Reporting a vulnerability

Please do **not** open a public issue. Use GitHub's
[private vulnerability reporting](https://github.com/KingsleyTechie/fpudirect-python/security/advisories/new)
or email the maintainers (addresses in `pyproject.toml`). Include a description, the
affected version and, if possible, a minimal reproduction. You will receive an
acknowledgement within five working days.
