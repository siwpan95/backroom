# -*- coding: utf-8 -*-
"""backroom · 引擎运行时注入点（M3 新增，取代已删除的 engine.py）。

底座迁移后，本模块是**全仓唯一**持有「引擎件来源」的地方——但与 M1 的
engine.py 有本质区别：本文件 **不含一行 ``import world3d``**，所有引擎件
经 superengine 契约 ``engine_core_source``（tdworld 服务）转发：

* **headless 四件**（``core``）：``make_machine`` / ``make_bus`` /
  ``make_aabb`` / ``resolve_axis`` —— kernel.py 消费；
* **GL 工厂表**（``gl``）：``gl_factories()`` 的 16 项惰性代理 ——
  world.py / app.py 消费（构造不开窗）。

注入路径（依赖方向：cordis 服务图是 composition root，对齐依赖注入调研结论
——显式构造注入优先，服务定位仅作无装配环境的兜底）：

1. **正式形态**：``BackroomService`` 桥接在 ``__cordis_init__`` 里
   ``runtime.set_engine(ctx.tdworld)``，并构造内核时显式传
   ``core=ctx.tdworld``（构造注入）；
2. **兜底形态**（纯测试 / 脚本直接 ``BackroomKernel(seed)``）：首次用到
   引擎件时惰性触发一次 headless 装配（``backroom.host.boot()``）——
   服务定位，只为兼容既有 13 项内核单测的直构路径。

无 superengine 环境：import 本模块**不炸**（mapgen 纯消费者不受影响）；
首次触碰引擎件时才 fail loud 并给修复指引——不静默。
"""
from __future__ import annotations

from typing import Any, Callable, Dict

__all__ = ["set_engine", "get_engine", "core", "gl", "engine_ready"]

_state: Dict[str, Any] = {"tdworld": None}


def set_engine(tdworld) -> None:
    """注入 tdworld 服务（BackroomService 桥接调用；幂等）。"""
    _state["tdworld"] = tdworld


def engine_ready() -> bool:
    return _state["tdworld"] is not None


def get_engine():
    """取 tdworld 服务；未注入则惰性触发一次 headless 装配（兜底形态）。"""
    if _state["tdworld"] is None:
        from .host import boot                       # noqa: PLC0415 函数级 import 防环
        boot()                                       # 桥接 __cordis_init__ 会 set_engine
    if _state["tdworld"] is None:
        raise RuntimeError(
            "headless 装配后仍无 tdworld 服务 —— 检查 configs/cordis.backroom.yml "
            "的 tdworld entry 与 BackroomService 的 inject 声明")
    return _state["tdworld"]


class _CoreProxy:
    """headless 核心件代理（engine_core_source 契约的直接转发）。"""

    def make_machine(self, *a: Any, **kw) -> Any:
        return get_engine().make_machine(*a, **kw)

    def make_bus(self, *a: Any, **kw) -> Any:
        return get_engine().make_bus(*a, **kw)

    def make_aabb(self, *a: Any, **kw) -> Any:
        return get_engine().make_aabb(*a, **kw)

    def resolve_axis(self, *a: Any, **kw) -> Any:
        return get_engine().resolve_axis(*a, **kw)


class _GLProxy:
    """GL 工厂表代理：``gl.Renderer`` 即 ``gl_factories()['Renderer']``。

    惰性 + 缓存：第一次属性访问才装配并取工厂表；键集由 superengine
    tests/test_engine_core 钉死（16 项），拼错键名 AttributeError 给出可用清单。
    """

    _factories: Dict[str, Callable[..., Any]] | None = None

    def _table(self) -> Dict[str, Callable[..., Any]]:
        if _GLProxy._factories is None:
            _GLProxy._factories = dict(get_engine().gl_factories())
        return _GLProxy._factories

    def __getattr__(self, name: str) -> Callable[..., Any]:
        try:
            return self._table()[name]
        except KeyError:
            avail = ", ".join(sorted(self._table()))
            raise AttributeError(
                f"gl 工厂表没有 {name!r}（可用：{avail}）——键集见 "
                "superengine.bridges.tdworld_bridge.ENGINE_GL_FACTORIES") from None


#: headless 核心件（kernel.py 消费）
core = _CoreProxy()
#: GL 工厂表（world.py / app.py 消费）
gl = _GLProxy()
