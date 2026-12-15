# Collatz-Seeded Backoff (Kubernetes demo)

Deterministic, collision-free backoff scheduling using a Collatz-seeded affine permutation.

## Why this exists

Standard exponential backoff with random jitter reduces the thundering herd problem, but:
- RNG jitter can clump (collisions)
- fairness is probabilistic
- debugging is harder

Here we use a per-retry-step bijection:

offset_k(id) = (a_k * id + b_k) mod M

where (a_k, b_k) are generated cheaply from Collatz iterations. This gives:
- no collisions per retry step (for distinct IDs mod M)
- deterministic replays and debugging
- tiny compute footprint

## Collision-free conditions (and proof sketch)

- Use a stable numeric ID per pod (StatefulSet ordinal is perfect)
- Ensure `BACKOFF_SLOTS_M >= replicas`
- Choose `BACKOFF_SLOTS_M` as a power-of-two

An affine map `f(x) = (a * x + b) mod M` is a bijection iff `gcd(a, M) = 1`.
For power-of-two M, any odd `a` is invertible. This implementation forces `a_k` odd
and falls back to `a_k = 1` if `gcd(a_k, M) != 1`.

The sleep cap applies to the whole retry window. Near the cap the window stops
moving later, so the assigned slots keep their spacing. If the cap is shorter
than the configured window, the scheduler spreads the slots across the available
microseconds. Distinct slots give distinct scheduled waits when the cap contains
at least `M` integer timestamps, counting zero. Actual wake-up times also depend
on the operating system timer.

## Simple intuition (minimal math)

Think of M slots in a ring. For a fixed retry step, we pick two numbers `a` and `b`:
- `a` tells you how far to jump around the ring per ID
- `b` is a fixed shift for everyone

If `a` is coprime to M, each ID lands on a unique slot, so there are no collisions
at that retry step. The Collatz sequence is just a cheap way to pick new `a, b`
values per step.

## Caveats and security notes

- If `replicas > M`, collisions are guaranteed by the pigeonhole principle.
- Deterministic schedules are predictable; for adversarial environments, consider
  a hybrid mode with RNG jitter or per-deploy seed rotation.
- The cap bounds scheduled waits. Computing the Collatz iterate still takes time proportional to the retry index.

## Python usage

```python
from collatz_backoff import BackoffConfig, CollatzBackoff

cfg = BackoffConfig(slots_M=1024, slot_ms=1, collatz_seed=27)
b = CollatzBackoff(cfg)
wait_s = b.wait_seconds(node_id=3, retry_k=5)
```

## Demo (local)

```bash
python -m pip install -e .
python demo_client.py
```

Configure with env vars (defaults are in code):
- `POD_NAME`
- `TARGET_URL`
- `BACKOFF_BASE_SECONDS`
- `BACKOFF_SLOT_MS`
- `BACKOFF_SLOTS_M`
- `COLLATZ_SEED`
- `BACKOFF_CAP_SECONDS`
- `MAX_RETRIES`
- `PROBE_TIMEOUT`
- `HYBRID_RNG_PROB` (0.0 disables; >0 enables mixed RNG jitter)
- `HYBRID_RNG_SEED` (seed for RNG in hybrid mode)

## Docker

```bash
docker build -t kugguk2022/collatz_backoff:latest .
docker push EncapsulatorP/collatz_backoff:latest
```

## Kubernetes

Apply the demo manifests:

```bash
kubectl apply -f k8s/
```

The StatefulSet uses the pod name for a stable ordinal ID and runs `demo_client.py`.

## Scripts

Show offsets and waits:

```bash
python scripts/show_offsets.py
```

Compare collision counts against random jitter:

```bash
python scripts/benchmark_jitter.py --slots 1024 --replicas 128 --steps 20
```

Hybrid test mode (deterministic + RNG). This is not collision-free and is only
for benchmarking predictability tradeoffs:

```bash
python scripts/benchmark_jitter.py --mode hybrid --hybrid-prob 0.1
```

## Tests

```bash
python -m pip install -e . -r requirements-dev.txt
python -m pytest -q
```

## License

Code is released under the [MIT License](LICENSE). Research notes, proofs and
figures are released under [CC BY 4.0](LICENSE-CONTENT.md).

<img src="https://raw.githubusercontent.com/EncapsulatorP/EncapsulatorP.github.io/main/assets/onionline.svg" width="420" alt="Onionline: a wireframe torus turns into an onion and then into a Klein bottle. Free the onions from the torus.">

<sub>The “onionline” mark is decorative project artwork and does not modify or restrict either licence.</sub>
