from random import Random

from simplified_mayo.demo import demonstrate


class _DeterministicTestRandomSource:
    def __init__(self, seed: int) -> None:
        self._random = Random(seed)

    def randbelow(self, upper_bound: int) -> int:
        return self._random.randrange(upper_bound)

    def token_bytes(self, length: int) -> bytes:
        return self._random.getrandbits(length * 8).to_bytes(length, "big")


def test_alice_bob_eve_demo_for_all_supported_modes() -> None:
    results = demonstrate(_DeterministicTestRandomSource(20261128))
    assert tuple(result.k for result in results) == (2, 3, 4)
    for result in results:
        assert result.bob_accepts_original
        assert result.eve_changed_message_rejected
        assert result.eve_changed_signature_rejected
        assert result.eve_malformed_signature_rejected
