# -*- coding: utf-8 -*-
"""backroom · 装配宿主（M2 起为 ``superengine.assembly`` 的薄调用）。

M1 曾是自持装配宿主（三道门禁逻辑照搬自 superengine.assembly）—— 原因是
v0.1.1 的 entry 白名单写死 ``superengine.bridges.``，backroom 自己的桥接挂不进。
v0.1.2 白名单参数化（``extra_prefixes``）后，本文件收敛为：

* 门禁逻辑只留一份在 superengine 仓（白名单 / 预 import / ACTIVE 断言）；
* backroom 只声明两件自己的事：**追加前缀** ``backroom.bridges.`` 与
  **默认配置树** ``configs/cordis.backroom.yml``；
* ``boot()`` 返回值在 superengine 报告之上补充 backroom 服务快照与
  异常区命名样例（selfcheck / tests 消费）。

用法
----
    python -m backroom.host                 # 装配自检（headless）
    python -m backroom.host --report       # 额外打印契约与服务快照
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from superengine.assembly import (AssemblyError,  # noqa: F401
                                      boot as _se_boot, fiber_report)
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "superengine 不可用：先跑 scripts/fetch_engine_wheels.py 拿 "
        "发行版附件 wheel 并 pip install，原始错误：" + str(exc)) from exc

__all__ = ["AssemblyError", "EXTRA_PREFIXES", "config_path",
           "boot", "fiber_report", "main"]

#: 本仓桥接模块的放行前缀 —— 交给 superengine.assembly 的 extra_prefixes
EXTRA_PREFIXES = ("backroom.bridges.",)

CONFIG_DIR = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "configs"))


def config_path(name: str = "cordis.backroom.yml") -> str:
    return os.path.join(CONFIG_DIR, name)


def boot(config: str = None,
         want=("worldbuilder", "tdworld", "backroom")):
    """经 superengine.assembly 装配 backroom 配置树，返回 ``(ctx, 报告)``。

    报告 = superengine 的 fibers 快照 + backroom 服务状态与异常区命名样例
    （anomaly_sample，验证 grammar_names 契约消费链路）。
    """
    ctx, report = _se_boot(config or config_path(), want,
                           extra_prefixes=EXTRA_PREFIXES)
    svc = getattr(ctx, "backroom", None)
    if svc is not None:
        report["backroom"] = svc.status()
        report["anomaly_sample"] = [svc.anomaly_name(level, 20261019)
                                    for level in range(5)]
    return ctx, report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="backroom · 超级引擎装配自检（headless）")
    ap.add_argument("--config", default=None, help="配置树路径（默认 configs/cordis.backroom.yml）")
    ap.add_argument("--report", action="store_true", help="打印 fiber 与服务快照")
    args = ap.parse_args(argv)

    try:
        ctx, report = boot(args.config)
    except Exception as exc:                                # noqa: BLE001
        print(f"[assembly] 装配失败: {type(exc).__name__}: {exc}")
        print("BACKROOM_ASSEMBLY_FAILED")
        return 1

    print("[assembly] 装配完成，fiber 状态：")
    for f in report["fibers"]:
        print(f"  ok: {f['name']} {f['state']} inject={f['inject']}")
    if args.report:
        br = report.get("backroom")
        if br:
            print(f"[assembly] backroom 服务: {br}")
            for i, name in enumerate(report.get("anomaly_sample", [])):
                print(f"[assembly]   anomaly_name(L{i}, 20261019) = {name}")
    print("BACKROOM_ASSEMBLY_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
