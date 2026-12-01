# -*- coding: utf-8 -*-
"""backroom · cordis 桥接包。

装配树（``configs/cordis.backroom.yml``）的 entry ``name`` 必须以
``backroom.bridges.`` 前缀开头（``backroom/host.py`` 白名单门禁，
与 superengine.assembly 的 ``superengine.bridges.`` 门禁同款纪律：
name 会被 cordis 直接 import，等同执行代码）。
"""
