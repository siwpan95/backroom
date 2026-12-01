# -*- coding: utf-8 -*-
"""backroom 内核桥接：把漫游内核挂到 cordis 服务图上（托管而非替换）。

范式对齐 superengine 的 ``AnengineBridge``——**托管而非替换**：外层 cordis
负责生命周期与依赖注入（inject worldbuilder），内核本身仍是
``backroom.kernel.BackroomKernel``，不感知 cordis。

本桥接是 backroom 在超级引擎装配图上的**正式挂载点**：

* ``inject worldbuilder`` —— 消费 ``worldspec_source`` 契约里的
  ``grammar_names``（文法命名）给异常区/事件行起名（M1-4 首个契约消费项）；
* M3 起 inject ``tdworld`` —— engine.py 已删除，内核与表现层的引擎件
  全部经 ``engine_core_source`` 契约注入：桥接在 ``__cordis_init__`` 里
  ``runtime.set_engine(ctx.tdworld)``，构造内核时显式传 ``core=ctx.tdworld``
  （cordis 服务图 = composition root，构造注入优先；runtime 代理仅作
  无装配环境的兑底）。

设计纪律（对齐 anengine_bridge / world3d.games 先例）：

* 桥接**不含算法**：只做「内核实例的托管 + 契约消费的转发」；
* 同 seed 必得同内核（确定性是录制与验收的前提，kernel 已保证）；
* headless 可建：构造不开窗、不建 GL 上下文。
"""
from __future__ import annotations

from typing import Any, Dict

try:
    from cordis import Service
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "cordis 不可用：backroom 的引擎底座是 superengine（3dworld wheel "
        "自带 vendored cordis）。先跑 scripts/fetch_engine_wheels.py 拿 "
        "wheel 再 pip install，原始错误：" + str(exc)) from exc

from ..kernel import DEFAULT_SEED, BackroomKernel, LEVEL_NAMES
from .. import runtime

__all__ = ["BackroomService", "BACKROOM_GRAMMAR"]

#: 后室味儿的替换文法 —— 交给 worldbuilder 的 ``grammar_names`` 展开。
#: 符号用 ``#name#`` 引用；起始符号恒为 ``origin``（namegen 约定）。
BACKROOM_GRAMMAR: Dict[str, list] = {
    "origin": [
        "#mood#的#thing#", "#thing#与#thing#", "无人认领的#thing#",
        "#mood#的#thing#（第#floor#层）",
    ],
    "mood": ["嗡鸣", "潮湿", "霉味", "无人", "闪烁", "无穷延伸", "低语"],
    "thing": ["走廊", "房间", "转角", "门缝", "天花板", "地毯", "配电间", "隔间"],
    "floor": ["0", "1", "2", "3", "4"],
}


class BackroomService(Service):
    """托管 ``BackroomKernel`` 的 cordis 服务（挂载名 ``backroom``）。

    满足的契约面（M1 期，backroom 自持装配的本地约定；M2 起逐个上提为
    superengine 注册表里的正式契约）：

    * ``new_kernel(seed)`` —— 建一个被托管的内核（同 seed 同世界）；
    * ``hosted`` —— 懒建的默认内核（config ``seed``）；
    * ``anomaly_name(level, seed)`` —— 经 worldbuilder ``grammar_names``
      生成确定性的异常区名；worldbuilder 缺席时降级为层级表名。
    """

    provide = "backroom"
    #: M3：消费 worldbuilder（grammar_names）+ tdworld（engine_core_source）。
    inject: Dict[str, None] = {"worldbuilder": None, "tdworld": None}

    def __init__(self, ctx, config):
        super().__init__(ctx, "backroom")
        cfg = config or {}
        self.config = cfg
        self._seed = int(cfg.get("seed", DEFAULT_SEED))
        self._kernel = None

    def __cordis_init__(self):
        """注入就绪后：把 tdworld 服务登记到 runtime（engine_core_source 通道）。"""
        td = getattr(self.ctx, "tdworld", None)
        if td is not None:
            runtime.set_engine(td)
        return None

    # ---- 托管（学 anengine_bridge.hosted 的懒建式） ----
    def new_kernel(self, seed: int = None) -> Any:
        """新建一个被托管的漫游内核（同 seed 同世界，确定性；
        引擎核心构造注入：core=tdworld 服务）。"""
        return BackroomKernel(seed=self._seed if seed is None else int(seed),
                              core=getattr(self.ctx, "tdworld", None))

    @property
    def hosted(self) -> BackroomKernel:
        """本服务持有的默认内核（懒建）。"""
        if self._kernel is None:
            self._kernel = self.new_kernel()
        return self._kernel

    # ---- 契约消费：worldspec_source.grammar_names ----
    def anomaly_name(self, level: int = 0, seed: int = 0) -> str:
        """某层某区块的异常区名字（确定性：同 seed 同名）。

        经 worldbuilder 的 ``grammar_names``（文法命名契约）生成；
        worldbuilder 服务不在装配图上时降级为层级表名——**降级不静默**，
        返回值带 ``fallback:`` 前缀，装配自检可断言。
        """
        wb = getattr(self.ctx, "worldbuilder", None)
        if wb is None:
            return f"fallback: {LEVEL_NAMES[min(level, len(LEVEL_NAMES) - 1)]}"
        names = wb.grammar_names(BACKROOM_GRAMMAR, n=1,
                                 seed=(int(seed) * 31 + int(level)) & 0x7FFFFFFF)
        return str(names[0])
    def contract_report(self) -> Dict[str, str]:
        """契约快照（superengine.assembly.boot 的报告统一入口）。

        backroom 目前**不声明**版本化契约（消费方而非提供方：
        grammar_names 经 worldbuilder 服务直取）。提供方侧的快照
        由 worldbuilder/tdworld 各自的 ``contract_report`` 报告。
        """
        return {"(consumer)": "grammar_names <- worldbuilder (无版本化声明)"}

    def status(self) -> dict:
        """诊断快照（装配自检与排障用）。"""
        k = self.hosted
        return {
            "seed": k.seed,
            "level": k.level,
            "fsm": k.fsm.current,
            "worldbuilder": getattr(self.ctx, "worldbuilder", None) is not None,
            "tdworld": getattr(self.ctx, "tdworld", None) is not None,
        }


#: cordis Loader 按 entry ``name`` import 模块后取其 ``default``（Service 类）
default = BackroomService
