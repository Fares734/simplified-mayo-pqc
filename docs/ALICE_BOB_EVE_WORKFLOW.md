# Alice, Bob, and Eve Workflow

The project demo runs the same workflow independently for `k=2` and `k=3`.
Each run generates an educational keypair and a signature using the OS-backed
random source by default.

```text
Alice                         Bob                         Eve
  | generate (pk, sk)          |                           |
  | sign(message, sk)          |                           |
  |---- message, signature --->|                           |
  |                            | verify(message, sig, pk)  |
  |                            | accepts                   |
  |                            |                           |
  |                            |<--- changed message ------|
  |                            | rejects                   |
  |                            |<--- changed signature ----|
  |                            | rejects                   |
  |                            |<--- truncated signature --|
  |                            | rejects                   |
```

Run after installing the project in its virtual environment:

```powershell
python -m simplified_mayo.demo
```

The program prints the accept/reject outcomes for each `k`. `tests/test_demo.py`
executes the same workflow with a test-only deterministic random source and
asserts each outcome. Deterministic randomness is not used by default.

This demonstrates functional consistency and tamper rejection for the toy
equation. It does not show resistance to cryptanalysis or provide a real
signature security guarantee. `k=4` is also included as a custom
educational Cauchy-whipped signing mode; it is not official MAYO.
