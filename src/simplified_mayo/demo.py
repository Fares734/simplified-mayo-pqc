"""Alice, Bob, and Eve demonstration for the educational signature modes."""

from __future__ import annotations

from dataclasses import dataclass

from .keys import generate_keypair
from .rng import RandomSource
from .scheme import SIGNATURE_HEADER_BYTES, sign
from .verification import verify


@dataclass(frozen=True)
class DemoResult:
    k: int
    bob_accepts_original: bool
    eve_changed_message_rejected: bool
    eve_changed_signature_rejected: bool
    eve_malformed_signature_rejected: bool


def demonstrate(
    rng: RandomSource | None = None,
) -> tuple[DemoResult, ...]:
    """Run the same valid/tampered-message cases for supported k values."""
    message = b"Alice's educational MAYO-style signature demonstration."
    results: list[DemoResult] = []
    for k in (2, 3, 4):
        keypair = generate_keypair(rng)
        signature = sign(message, keypair.secret, k=k, rng=rng)
        changed_signature = bytearray(signature)
        changed_signature[SIGNATURE_HEADER_BYTES] ^= 0x01
        results.append(
            DemoResult(
                k=k,
                bob_accepts_original=verify(message, signature, keypair.public),
                eve_changed_message_rejected=not verify(
                    message + b" altered",
                    signature,
                    keypair.public,
                ),
                eve_changed_signature_rejected=not verify(
                    message,
                    bytes(changed_signature),
                    keypair.public,
                ),
                eve_malformed_signature_rejected=not verify(
                    message,
                    signature[:-1],
                    keypair.public,
                ),
            )
        )
    return tuple(results)


def main() -> None:
    print("Educational GF(16) MAYO-style demo (not official MAYO or secure)")
    for result in demonstrate():
        print(f"k={result.k}:")
        print(f"  Bob accepts Alice's original: {result.bob_accepts_original}")
        print(
            "  Bob rejects Eve's changed message: "
            f"{result.eve_changed_message_rejected}"
        )
        print(
            "  Bob rejects Eve's changed signature: "
            f"{result.eve_changed_signature_rejected}"
        )
        print(
            "  Bob rejects Eve's malformed signature: "
            f"{result.eve_malformed_signature_rejected}"
        )


if __name__ == "__main__":
    main()
