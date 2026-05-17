"""Short numeric verification codes (e.g. for the password-reset flow).

Uses `secrets` so the code is cryptographically random — predictable PRNGs
would let an attacker who knows the request timing brute-force valid codes
faster than the Redis TTL allows.
"""

from __future__ import annotations

import secrets


def generate_numeric_code(length: int = 6) -> str:
    """Return a zero-padded decimal string of the given length."""
    if length <= 0:
        raise ValueError("length must be positive")
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"
