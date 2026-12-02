from random import Random

from simplified_mayo.keys import (
    M,
    N,
    OIL,
    V,
    evaluate_public_on_oil,
    evaluate_secret_oil_subspace,
    generate_keypair,
)
from simplified_mayo.gf16 import add, multiply
from simplified_mayo.linalg import mat_vector_multiply
from simplified_mayo.linalg import matrix_rank


class _DeterministicTestRandomSource:
    """Test-only reproducible source; never imported by the application."""

    def __init__(self, seed: int) -> None:
        self._random = Random(seed)

    def randbelow(self, upper_bound: int) -> int:
        return self._random.randrange(upper_bound)

    def token_bytes(self, length: int) -> bytes:
        return self._random.getrandbits(length * 8).to_bytes(length, "big")


def _direct_public_evaluation(public, vector: list[int]) -> list[int]:
    vinegar = vector[:V]
    oil = vector[V:]
    output: list[int] = []
    for component in range(M):
        value = 0
        for i in range(V):
            for j in range(i, V):
                value = add(
                    value,
                    multiply(
                        public.p1[component][i][j],
                        multiply(vinegar[i], vinegar[j]),
                    ),
                )
            for j in range(OIL):
                value = add(
                    value,
                    multiply(
                        public.p2[component][i][j],
                        multiply(vinegar[i], oil[j]),
                    ),
                )
        for i in range(OIL):
            for j in range(i, OIL):
                value = add(
                    value,
                    multiply(
                        public.p3[component][i][j],
                        multiply(oil[i], oil[j]),
                    ),
                )
        output.append(value)
    return output


def test_key_dimensions_and_oil_subspace_property() -> None:
    for _ in range(20):
        keypair = generate_keypair()
        assert len(keypair.public.p1) == M
        assert len(keypair.public.p2) == M
        assert len(keypair.public.p3) == M
        assert all(len(component) == V for component in keypair.public.p1)
        assert all(
            len(row) == V
            for component in keypair.public.p1
            for row in component
        )
        assert all(
            len(row) == OIL
            for component in keypair.public.p2
            for row in component
        )
        assert all(
            len(component) == OIL
            and all(len(row) == OIL for row in component)
            for component in keypair.public.p3
        )
        assert len(keypair.secret.oil_subspace) == V
        assert all(len(row) == OIL for row in keypair.secret.oil_subspace)
        assert keypair.public.to_quadratic_map().n == N
        assert keypair.secret.p1 == keypair.public.p1
        assert keypair.secret.p2 == keypair.public.p2
        assert keypair.secret.p3 == keypair.public.p3
        assert evaluate_secret_oil_subspace(keypair.public, keypair.secret) == [0] * M


def test_every_generated_oil_subspace_has_rank_four() -> None:
    for seed in range(100):
        keypair = generate_keypair(_DeterministicTestRandomSource(seed))
        assert len(keypair.secret.oil_subspace) == V
        assert all(len(row) == OIL for row in keypair.secret.oil_subspace)
        assert matrix_rank([list(row) for row in keypair.secret.oil_subspace]) == OIL


def test_public_map_evaluation_on_small_oil_vectors() -> None:
    keypair = generate_keypair()
    public_map = keypair.public.to_quadratic_map()
    oil_subspace = keypair.secret.oil_subspace
    for a in range(16):
        oil = [a, 1, 2, 3]
        vinegar = mat_vector_multiply(oil_subspace, oil)
        assert public_map.evaluate(vinegar + oil) == [0] * M
        assert evaluate_public_on_oil(keypair.public, keypair.secret, oil) == [0] * M


def test_public_p3_cancels_every_oil_monomial_independently() -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(2026))
    oil_matrix = keypair.secret.oil_subspace
    public = keypair.public
    for component in range(M):
        for i in range(OIL):
            coefficient = public.p3[component][i][i]
            for a in range(V):
                for b in range(a, V):
                    coefficient = add(
                        coefficient,
                        multiply(
                            public.p1[component][a][b],
                            multiply(oil_matrix[a][i], oil_matrix[b][i]),
                        ),
                    )
                coefficient = add(
                    coefficient,
                    multiply(
                        public.p2[component][a][i],
                        oil_matrix[a][i],
                    ),
                )
            assert coefficient == 0

        for i in range(OIL):
            for j in range(i + 1, OIL):
                coefficient = public.p3[component][i][j]
                for a in range(V):
                    for b in range(a, V):
                        first = multiply(oil_matrix[a][i], oil_matrix[b][j])
                        second = multiply(oil_matrix[a][j], oil_matrix[b][i])
                        coefficient = add(
                            coefficient,
                            multiply(
                                public.p1[component][a][b],
                                add(first, second),
                            ),
                        )
                    coefficient = add(
                        coefficient,
                        multiply(
                            public.p2[component][a][j],
                            oil_matrix[a][i],
                        ),
                    )
                    coefficient = add(
                        coefficient,
                        multiply(
                            public.p2[component][a][i],
                            oil_matrix[a][j],
                        ),
                    )
                assert coefficient == 0


def test_independent_public_evaluation_matches_map_for_all_six_equations() -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(2718))
    vector = [((index * 7) + 3) % 16 for index in range(N)]
    public_map = keypair.public.to_quadratic_map()
    assert _direct_public_evaluation(keypair.public, vector) == public_map.evaluate(vector)
    assert len(_direct_public_evaluation(keypair.public, vector)) == 6


def test_seeded_test_randomness_is_reproducible() -> None:
    first = generate_keypair(_DeterministicTestRandomSource(42))
    repeated = generate_keypair(_DeterministicTestRandomSource(42))
    different = generate_keypair(_DeterministicTestRandomSource(43))
    assert first == repeated
    assert first != different


def test_keypair_repr_redacts_secret_key_data() -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(31415))
    secret_repr = repr(keypair.secret)
    keypair_repr = repr(keypair)
    assert secret_repr == "SecretKey(<redacted>)"
    assert "oil_subspace" not in secret_repr
    assert "oil_subspace" not in keypair_repr


def test_public_map_evaluation_at_zero() -> None:
    keypair = generate_keypair()
    public_map = keypair.public.to_quadratic_map()
    assert public_map.evaluate([0] * N) == [0] * M
