# -*- coding: utf-8 -*-
"""backroom · 引擎引用收敛点（M1 新增，M3 拔除）。

**全仓唯一 ``import world3d`` 的地方** —— 纪律对齐 superengine bridges
「唯一 import 处」：backroom 其余任何模块（kernel / world / app / tests）
一律 ``from .engine import …``，不得直接触碰 world3d。

这个文件是底座替换的过渡产物：

* M1（现在）：收敛。18 处散装 import → 单文件，可 grep、可审计，
  消费 3dworld 的面一目了然（对照 ``docs/superengine-refactor/world3d-imports.md``）；
* M2（superengine 侧）：桥接面扩建——下表中的引擎件逐个上提为跨仓契约，
  由 tdworld 服务（或 app_host 工厂）经装配图提供；
* M3（拔除）：本文件删除，kernel/world/app 改为从装配 ctx 拿服务注入，
  全仓 ``import world3d`` 清零（grep 门禁进 tests）。

headless 纪律：本文件顶层 import 在无显示环境安全（已实测：
``import world3d.engine.app`` 不需要 GL 上下文；tkinter 缺失有优雅降级）。
"""
from __future__ import annotations

# ---- 内核件（headless，纯逻辑；kernel.py 消费） ------------------------
from world3d.engine.fsm import Machine
from world3d.engine.frustum import AABB
from world3d.engine.orchestration import Bus
from world3d.engine.physics import resolve_axis

# ---- 几何 / 材质件（world.py 消费；proctex 材质构造需 GL 上传） --------
from world3d.engine.geometry import MeshData, box
from world3d.engine.greedy_mesh import layer_mesh
from world3d.engine.postfx import PostSettings
from world3d.engine.proctex import material_from

# ---- 表现件（GL 密切；world.py / app.py 消费） ------------------------
from world3d.engine.app import EngineApp, run
from world3d.engine.camera import FlyCamera
from world3d.engine.env import LightEnvironment
from world3d.engine.framegraph import standard_3d_plan
from world3d.engine.mesh import InstancedMesh, Mesh
from world3d.engine.renderer import Renderer
from world3d.engine.scene import Node, Scene
from world3d.engine.shaders import get

#: 引用面快照 —— M2 契约扩建的输入，M3 拔除的验收对照
ENGINE_SURFACE = {
    'kernel': ('Machine', 'AABB', 'Bus', 'resolve_axis'),
    'world': ('FlyCamera', 'LightEnvironment', 'standard_3d_plan', 'MeshData',
              'box', 'layer_mesh', 'InstancedMesh', 'Mesh', 'PostSettings',
              'material_from', 'Renderer', 'Node', 'Scene', 'get'),
    'app': ('EngineApp', 'run'),
}

__all__ = [name for names in ENGINE_SURFACE.values() for name in names]
