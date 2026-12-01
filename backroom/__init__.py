# -*- coding: utf-8 -*-
"""**backroom · 无尽阈室** —— 伪无限后室漫游（底座：superengine 装配层）。

原项目是 pygame 2D 光线投射演示（1349 行，地图/渲染/实体/音频揉在一起）。
本版本按 **3dworld 分层范式**重构，只保留并强化其核心资产——**伪无限区块地图**，
渲染交由 3dworld 的三维管线承担。

M3 起（v3.0.0）**底座更换完成**：全仓零 ``import world3d``，引擎件不再直连，
而是挂在 superengine 装配层上经 ``engine_core_source`` 契约注入
（composition root = cordis 服务图；注入点 ``backroom/runtime.py``）。

分层
----
=================  ============================================  ==============
模块               职责                                          依赖
=================  ============================================  ==============
``mapgen``         伪无限区块地图（纯算法）                      仅标准库
``kernel``         玩家 / 层级 / 事件编排 / 寻路 / auto-pilot    契约注入引擎件
``world``          场景渲染（PBR + 程序化材质 + 合批）           pyglet + 工厂表
``audio``          程序化音床                                    pyglet media
``app``            装配入口（HUD / 截图 / CLI）                  装配优先引导
=================  ============================================  ==============

依赖方向：``app`` → ``world`` → ``kernel`` → ``mapgen``，反向禁止；
引擎件方向：``kernel/world/app`` → ``runtime`` → tdworld 服务，全仓零 ``import world3d``
（``tests/test_convergence.py`` 机械门禁）。

依赖
----
superengine 发行版附件 wheel（``scripts/fetch_engine_wheels.py``）——
引擎能力（FSM / 事件总线 / 碰撞 / 程序化纹理 / 合批 / 渲染管线）
全部经装配图服务注入，不再直接依赖任何引擎 pip 包。
"""
from .kernel import (CELL, EYE, LEVEL_NAMES, LEVELS, MAX_LEVEL, WALK, WALL_H,
                     BackroomKernel)
from .mapgen import (CHUNK, TILE_ANOMALY, TILE_FLOOR, TILE_PILLAR, TILE_WALL,
                     BackroomsGenerator, chunk_seed)

__version__ = '3.0.0'
__all__ = [
    '__version__',
    'BackroomKernel', 'BackroomsGenerator', 'chunk_seed',
    'CHUNK', 'CELL', 'EYE', 'WALK', 'WALL_H', 'MAX_LEVEL',
    'LEVELS', 'LEVEL_NAMES',
    'TILE_FLOOR', 'TILE_WALL', 'TILE_PILLAR', 'TILE_ANOMALY',
]
