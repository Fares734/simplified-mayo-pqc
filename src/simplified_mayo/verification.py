"""Public verification for educational GF(16) signatures."""

from __future__ import annotations

from .hashing import derive_challenge, message_digest
from .keys import PublicKey
from .scheme import (
    Signature,
    _relation_value,
    _require_supported_k,
)


def verify(message: bytes, encoded_signature: bytes, public: PublicKey) -> bool:
    """Verify an educational signature using only message and public key."""
    if not isinstance(message, bytes) or not isinstance(public, PublicKey):
        return False
    try:
        signature = Signature.decode(encoded_signature)
        schedule = _require_supported_k(signature.k)
        public_map = public.to_quadratic_map()
        challenge = derive_challenge(
            message_digest(message),
            signature.salt,
            signature.k,
        )
    except (IndexError, TypeError, ValueError):
        return False

    return _relation_value(
        public_map,
        signature.vectors,
        schedule,
        challenge,
    ) == list(challenge.target)
