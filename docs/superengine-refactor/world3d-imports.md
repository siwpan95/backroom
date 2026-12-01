# world3d 引用清单（M0 建档 · 2026-12-01）

> 用途：superengine 底座重构的对照表——M1 把这些引用收敛到
> `backroom/engine.py` 单点，M3 拔除该单点改为服务图注入。
> 建档口径：`grep -rn "world3d" --include="*.py"`，排除注释与 `__pycache__`。
> 拔除验收：本清单归零（grep 断言写进 tests）。

| # | 位置 | 引用 | 引擎件 | 迁移去向（M3） |
|---|---|---|---|---|
| 1 | backroom/kernel.py:30 | `from world3d.engine.fsm import Machine` | FSM 状态机 | tdworld 服务（headless 件直转） |
| 2 | backroom/kernel.py:31 | `from world3d.engine.frustum import AABB` | 包围盒 | tdworld 服务 |
| 3 | backroom/kernel.py:32 | `from world3d.engine.orchestration import Bus` | 事件总线 | tdworld 服务 |
| 4 | backroom/kernel.py:33 | `from world3d.engine.physics import resolve_axis` | 碰撞解算 | tdworld 服务 |
| 5 | backroom/world.py:33 | `from world3d.engine.camera import FlyCamera` | 相机 | tdworld 服务（GL 工厂） |
| 6 | backroom/world.py:34 | `from world3d.engine.env import LightEnvironment` | 灯光环境 | tdworld 服务（GL 工厂） |
| 7 | backroom/world.py:35 | `from world3d.engine.framegraph import standard_3d_plan` | 帧图 | tdworld 服务（GL 工厂） |
| 8 | backroom/world.py:36 | `from world3d.engine.geometry import MeshData, box` | 几何基元 | tdworld 服务（headless） |
| 9 | backroom/world.py:37 | `from world3d.engine.greedy_mesh import layer_mesh` | 贪心合批 | tdworld 服务（headless） |
| 10 | backroom/world.py:38 | `from world3d.engine.mesh import InstancedMesh, Mesh` | 网格 | tdworld 服务（GL 工厂） |
| 11 | backroom/world.py:39 | `from world3d.engine.postfx import PostSettings` | 后处理配置 | tdworld 服务 |
| 12 | backroom/world.py:40 | `from world3d.engine.proctex import material_from` | 程序化材质 | tdworld 服务（headless 几何 / GL 上传） |
| 13 | backroom/world.py:41 | `from world3d.engine.renderer import Renderer` | 渲染器 | tdworld 服务（GL 工厂） |
| 14 | backroom/world.py:42 | `from world3d.engine.scene import Node, Scene` | 场景图 | tdworld 服务（GL 工厂） |
| 15 | backroom/world.py:43 | `from world3d.engine.shaders import get` | 着色器 | tdworld 服务（GL 工厂） |
| 16 | backroom/app.py:19 | `from world3d.engine.app import EngineApp` | 应用宿主 | tdworld 服务（GL 工厂） |
| 17 | backroom/app.py:137 | `from world3d.engine.app import run` | 运行入口 | tdworld 服务（GL 工厂） |

## 分布统计

- kernel.py：4 处（全 headless，纯逻辑引擎件）
- world.py：11 处（8 处 GL 密切 + geometry/greedy_mesh/PostSettings 相对独立）
- app.py：2 处（EngineApp 宿主 + run 入口）
- tests / scripts / mapgen / audio：**0 处**（mapgen 零第三方依赖已兑现）

## M0 附带事实

- 净室 venv（Python 3.13.14）装四 wheel（PyPI/附件同源，sha256 `fd3c9e1d…` 等）→
  `python -m superengine.cli.boot --config …` → **SUPERENGINE_BOOT_OK**，
  5/5 fiber ACTIVE，8 契约版本+结构双校验通过；
- Python 3.14 装不了（watchdog<7 无适配轮），本地验证用 3.13，CI 钉 3.11 不变；
- PyPI 直连超时严重，镜像（阿里云）可用——fetch 脚本须支持 `--index-url` 参数。

## M2 落地事实（v0.1.2，2026-12-01）

- superengine 发 **v0.1.2**（Gitee release id 1393186，附件 5 件，远端 wheel
  sha256 回读与本机构建一致 `56d44932…`）：
  - 新契约 **engine_core_source**（1.0.0）：headless 四件转发
    （make_machine/make_bus/make_aabb/resolve_axis）+ GL 工厂表
    `gl_factories()` 16 项（构造不开窗）——下表 kernel 4 件全部被覆盖，
    world/app 16 件由工厂表覆盖，M3 拔除 engine.py 的注入通道已就绪；
  - assembly 白名单参数化（`extra_prefixes`）——本仓 host.py 已收编为
    `superengine.assembly.boot` 薄调用，三道门禁只留 superengine 一份；
- 3dworld 源码仓同步声明 `engine_core_source`（>=1.0,<2.0）；
- backroom 换轨：fetch 脚本 DEFAULT_TAG=v0.1.2、权威哈希表更新；
  venv 已装 0.1.2 wheel；BackroomService 补 `contract_report()`
  （消费者语义，无版本化声明）——`boot()` 报告统一入口需要它；
- 回归：13+4+2 测试全绿、两级 selfcheck OK、`--smoke` 真窗 GL EXIT_OK。
