# -*- coding: utf-8 -*-
"""backroom 引用收敛门禁（M1-5 新增，机械执行、不靠自觉）。

M1 纪律：全仓 ``import world3d`` / ``from world3d …`` **只允许出现在**
``backroom/engine.py`` 单点（其余模块一律 ``from .engine import …``）。
M3 拔除收敛点后本门禁收紧为**全仓归零**——届时只需删掉 ALLOWED 集合里的
engine.py。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCAN_DIRS = [ROOT / "backroom", ROOT / "tests", ROOT / "scripts"]
SCAN_FILES = [ROOT / "main.py", ROOT / "cli.py", ROOT / "selfcheck.py"]
ALLOWED = {ROOT / "backroom" / "engine.py"}

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def _scan():
    """返回 [(file, lineno, line)] —— 所有 world3d import 语句。"""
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
                if s.startswith(("import world3d", "from world3d")) and p not in ALLOWED:
                    hits.append((p, i, s))
    return hits


@test
def test_world3d_only_in_engine_py():
    hits = _scan()
    assert not hits, "world3d 引用逃出收敛点 backroom/engine.py：\n" + \
        "\n".join(f"  {p.relative_to(ROOT)}:{i}: {s}" for p, i, s in hits)


@test
def test_engine_surface_documented():
    """收敛点必须声明 ENGINE_SURFACE（M2 契约扩建的输入，不许裸 import）。"""
    import backroom.engine as eng
    assert set(eng.__all__) == set(
        n for names in eng.ENGINE_SURFACE.values() for n in names), \
        "ENGINE_SURFACE 与 __all__ 不同步"
    assert set(eng.ENGINE_SURFACE) == {"kernel", "world", "app"}, \
        "ENGINE_SURFACE 缺少消费方分组"


def main() -> int:
    for fn in TESTS:
        fn()
        print(f"  PASS  {fn.__name__}")
    print(f"{len(TESTS)}/{len(TESTS)} passed")
    print("ALL_CONVERGENCE_TESTS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
