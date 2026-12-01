# -*- coding: utf-8 -*-
"""backroom · 自持装配宿主（M1 过渡件，M2 起收编进 superengine.assembly）。

职责与 ``superengine.assembly`` 同构：按 ``configs/cordis.backroom.yml``
把服务挂到 cordis 服务图上，并跑**同款三道门禁**（逻辑照搬自
superengine.assembly，出处注明）：

1. **白名单校验 entry name** —— 只放行 ``superengine.bridges.*`` 与
   ``backroom.bridges.*``（name 会被 import = 执行代码）；
2. **先手工 import 再交给 Loader** —— cordis Loader 会吞掉插件构造期异常，
   先 import 让真实异常浮出来；
3. **终态断言 ACTIVE** —— 治「PENDING 静默」（依赖名拼错时 cordis 不报错、
   只是一直等）。

为什么 M1 是自持：superengine v0.1.1 的 ``ALLOWED_ENTRY_PREFIXES`` 写死
``superengine.bridges.``，backroom 自己的桥接挂不进去（见重构计划 §二
「关键缺口 3」）。M2 白名单参数化后，本文件收敛为对 ``superengine.assembly``
的薄调用（门禁逻辑只留一份在 superengine 仓）。

用法
----
    python -m backroom.host                 # 装配自检（headless）
    python -m backroom.host --report       # 额外打印契约与服务快照
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import yaml
    from cordis import Context
    from cordis.fiber import FiberState
    from cordis.loader import Loader
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "cordis / PyYAML 不可用：先跑 scripts/fetch_engine_wheels.py 拿 "
        "superengine 发行版附件 wheel 并 pip install，原始错误：" + str(exc)) from exc

__all__ = ["AssemblyError", "ALLOWED_ENTRY_PREFIXES", "config_path",
           "mount", "boot", "fiber_report", "main"]

#: entry name 白名单前缀（M2 将由 superengine.assembly 参数化接管）
ALLOWED_ENTRY_PREFIXES: Tuple[str, ...] = ("superengine.bridges.", "backroom.bridges.")

CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          os.pardir, "configs")


class AssemblyError(RuntimeError):
    """装配失败（依赖未就绪 / 插件构造异常）。"""


def config_path(name: str = "cordis.backroom.yml") -> str:
    return os.path.abspath(os.path.join(CONFIG_DIR, name))


def fiber_report(ctx) -> List[Dict[str, Any]]:
    """所有已注册插件的 fiber 状态快照（排障与门禁③共用）。"""
    out = []
    for _key, runtime in ctx.registry.entries():
        for fiber in list(runtime.fibers):
            out.append({
                "name": runtime.name,
                "state": FiberState(fiber.state).name if fiber.state is not None else "?",
                "inject": sorted(fiber.inject.keys()) if getattr(fiber, "inject", None) else [],
            })
    return out


def _validate_entry_names(data, path: str) -> None:
    """门禁①：白名单（对齐 superengine.assembly._validate_entry_names）。"""
    if not isinstance(data, list):
        raise AssemblyError(f"配置树 {path} 顶层必须是列表，实际 {type(data).__name__}")
    for i, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise AssemblyError(f"配置树 {path} 第 {i} 条不是 dict")
        name = entry.get("name")
        if not isinstance(name, str) or not name.startswith(ALLOWED_ENTRY_PREFIXES):
            raise AssemblyError(
                f"配置树 {path} 第 {i} 条 entry 的 name={name!r} 不在白名单内 —— "
                f"entry name 会被 cordis 直接 import（等同执行代码）。"
                f"允许前缀：{ALLOWED_ENTRY_PREFIXES}")


def _preimport(data) -> None:
    """门禁②：先手工 import 每个 entry 模块，防 Loader 吞构造期异常。"""
    for entry in data:
        importlib.import_module(entry["name"])


async def load_tree(ctx, path: str):
    """挂配置树（cordis 语义：update 前必须 drain 事件循环几轮）。"""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"配置树不存在: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    _validate_entry_names(data, path)
    _preimport(data)
    await ctx.plugin(Loader)
    loader = ctx.loader
    for _ in range(16):
        await asyncio.sleep(0)
    await loader.root.update(data)
    return loader


async def await_ready(ctx, loader, want: Sequence[str] = (), timeout: float = 10.0) -> bool:
    """等 want 里的服务全部可达；超时抛 AssemblyError（带缺失清单）。"""
    want = tuple(want)
    dt = 1.0 / 60.0
    elapsed = 0.0
    while elapsed < timeout:
        await loader.await_()
        await asyncio.sleep(0)
        if all(getattr(ctx, n, None) is not None for n in want):
            return True
        elapsed += dt
    missing = [n for n in want if getattr(ctx, n, None) is None]
    raise AssemblyError(
        f"配置树未在 {timeout}s 内就绪；缺失服务: {missing}\n"
        f"  fiber 状态: {fiber_report(ctx)}\n"
        "  提示：依赖名拼错 ⇒ fiber 停在 PENDING；构造异常先单独 import 该 entry 看。")


def _assert_all_active(ctx) -> None:
    """门禁③：所有 fiber 终态必须 ACTIVE —— 治 PENDING 静默。"""
    bad = [r for r in fiber_report(ctx) if r["state"] != "ACTIVE"]
    if bad:
        raise AssemblyError(f"装配后仍有 {len(bad)} 个 fiber 不在 ACTIVE：{bad}")


async def mount(config: str = None,
                want: Sequence[str] = ("worldbuilder", "tdworld", "backroom")):
    """完整装配：建 Context → 挂配置树 → 等服务 → 断言终态。返回 ctx。"""
    ctx = Context()
    loader = await load_tree(ctx, config or config_path())
    await await_ready(ctx, loader, want)
    _assert_all_active(ctx)
    return ctx


def boot(config: str = None,
         want: Sequence[str] = ("worldbuilder", "tdworld", "backroom")):
    """同步入口（包一层 asyncio.run），返回 ``(ctx, 诊断报告)``。"""
    ctx = asyncio.run(mount(config, want))
    report = {"fibers": fiber_report(ctx)}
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
