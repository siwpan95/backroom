# -*- coding: utf-8 -*-
"""backroom 装配单测（headless，需要引擎 wheel；缺席时跳过并明示）。

钉住的是**装配行为契约**（底座 = superengine，M1-5 起生效）：

1. 三服务真装配（worldbuilder / tdworld / backroom）全 fiber ACTIVE；
2. backroom 服务拿到 worldbuilder 注入（契约消费的前提）；
3. ``grammar_names`` 契约消费确定性：同 (level, seed) 必得同名；
4. 托管内核确定性：同 seed 的两个内核走同一条 auto-pilot 路径。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import backroom.host as host  # noqa: E402
    import backroom.bridges.kernel_bridge as kb  # noqa: E402
except ImportError as exc:
    print(f"SKIP test_assembly: engine/assembly unavailable ({exc})")
    print("  修复：python scripts/fetch_engine_wheels.py && pip install scripts/vendor/*.whl")
    raise SystemExit(0)

from backroom.kernel import DEFAULT_SEED  # noqa: E402

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


_ctx = None


def _boot():
    global _ctx
    if _ctx is None:
        _ctx, _report = host.boot()
    return _ctx


@test
def test_assembly_all_active():
    ctx = _boot()
    from backroom.host import fiber_report
    bad = [f for f in fiber_report(ctx) if f["state"] != "ACTIVE"]
    assert not bad, f"non-ACTIVE fibers: {bad}"


@test
def test_backroom_injects_worldbuilder():
    ctx = _boot()
    svc = getattr(ctx, "backroom")
    assert svc is not None, "backroom service missing from assembly"
    assert svc.status()["worldbuilder"], "worldbuilder injection lost"


@test
def test_grammar_names_deterministic():
    ctx = _boot()
    svc = getattr(ctx, "backroom")
    a = svc.anomaly_name(level=2, seed=42)
    b = svc.anomaly_name(level=2, seed=42)
    assert a == b, f"same (level,seed) must give same name: {a!r} vs {b!r}"
    assert not a.startswith("fallback:"), "grammar_names contract should be live"


@test
def test_hosted_kernel_deterministic():
    ctx = _boot()
    svc = getattr(ctx, "backroom")
    k1, k2 = svc.new_kernel(DEFAULT_SEED), svc.new_kernel(DEFAULT_SEED)
    k1.auto = k2.auto = True
    for _ in range(300):
        k1.step(1 / 60)
        k2.step(1 / 60)
    assert (round(k1.x, 6), round(k1.z, 6)) == (round(k2.x, 6), round(k2.z, 6)), \
        "same-seed kernels must walk identical paths"
    assert k1.chunks_seen == k2.chunks_seen, "chunk discovery must match"


def main() -> int:
    for fn in TESTS:
        fn()
        print(f"  PASS  {fn.__name__}")
    print(f"{len(TESTS)}/{len(TESTS)} passed")
    print("ALL_ASSEMBLY_TESTS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
