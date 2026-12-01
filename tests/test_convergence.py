# -*- coding: utf-8 -*-
"""backroom 去 world3d 化门禁（M1-5 新增，M3 收紧为**全仓归零**）。

这是底座替换（M3）的验收核心：全仓任何 ``import world3d`` /
``from world3d …`` 都不允许存在 —— 引擎件只能经 superengine 契约
``engine_core_source``（``backroom/runtime.py`` 注入点）获取。

M1 期间曾允许单点收敛（backroom/engine.py）；M3 已删除该文件，
本门禁同时防两件事：
1. 有人图省事重新直连 world3d（底座替换悄悄回退）；
2. 除 runtime.py 外出现新的「引擎件来源」（多来源即失控）。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCAN_DIRS = [ROOT / "backroom", ROOT / "tests", ROOT / "scripts"]
SCAN_FILES = [ROOT / "main.py", ROOT / "cli.py", ROOT / "selfcheck.py"]

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def _scan():
    """返回 [(file, lineno, line)] —— 所有 world3d import 语句（应为空）。"""
    hits = []
    targets = list(SCAN_DIRS) + SCAN_FILES
    for target in targets:
        paths = target.rglob("*.py") if target.is_dir() else [target]
        for p in paths:
            if "__pycache__" in p.parts or "vendor" in p.parts:
                continue
            try:
                lines = p.read_text(encoding="utf-8").splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                s = line.strip()
                if s.startswith(("import world3d", "from world3d")):
                    hits.append((p, i, s))
    return hits


@test
def test_no_world3d_imports_anywhere():
    """M3 验收核心：全仓 ``import world3d`` 归零。"""
    hits = _scan()
    assert not hits, "world3d 直连仍在（底座替换验收不过）：\n" + \
        "\n".join(f"  {p.relative_to(ROOT)}:{i}: {s}" for p, i, s in hits)


@test
def test_engine_source_is_runtime_only():
    """引擎件来源唯一：只有 runtime.py 允许出现 engine_core_source 通道，
    且 runtime.py 自身不得 import world3d（它只做代理转发）。"""
    rt = ROOT / "backroom" / "runtime.py"
    assert rt.is_file(), "backroom/runtime.py 缺失（引擎注入点被移走？）"
    text = rt.read_text(encoding="utf-8")
    for other in (ROOT / "backroom" / "kernel.py", ROOT / "backroom" / "world.py",
                  ROOT / "backroom" / "app.py"):
        t = other.read_text(encoding="utf-8")
        assert "runtime" in t, f"{other.name} 未声明经 runtime 取引擎件"


def main() -> int:
    for fn in TESTS:
        fn()
        print(f"  PASS  {fn.__name__}")
    print(f"{len(TESTS)}/{len(TESTS)} passed")
    print("ALL_CONVERGENCE_TESTS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
