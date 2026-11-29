import pytest

from simplified_mayo import rng


def test_default_field_randomness_uses_secrets(monkeypatch) -> None:
    monkeypatch.setattr(rng.secrets, "randbelow", lambda upper_bound: upper_bound - 1)
    assert rng.random_field_element() == 15


def test_default_byte_randomness_uses_secrets(monkeypatch) -> None:
    monkeypatch.setattr(
        rng.secrets,
        "token_bytes",
        lambda length: bytes([0xA5]) * length,
    )
    assert rng.random_bytes(3) == b"\xA5" * 3


def test_injected_random_source_output_is_validated() -> None:
    class InvalidSource:
        def randbelow(self, upper_bound: int) -> int:
            return upper_bound

        def token_bytes(self, length: int) -> bytes:
            return b""

    with pytest.raises(ValueError):
        rng.random_field_element(InvalidSource())
    with pytest.raises(ValueError):
        rng.random_bytes(1, InvalidSource())


@pytest.mark.parametrize("length", [True, 1.5, "2"])
def test_random_length_helpers_reject_non_integer_lengths(length) -> None:
    with pytest.raises(TypeError):
        rng.random_field_vector(length)
    with pytest.raises(TypeError):
        rng.random_bytes(length)
