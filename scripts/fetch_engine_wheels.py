# -*- coding: utf-8 -*-
"""backroom · 引擎依赖获取：从 superengine Gitee 发行版附件拉 wheel。

依赖来源纪律（底座重构 M1-2）
------------------------------
backroom 的引擎底座是 **superengine 超级引擎**（3dworld 已收编为其装配组件），
因此依赖不再是 PyPI 的 ``pip install 3dworld``，而是 superengine 的
**Gitee 发行版附件**（组合打包产物，四 wheel 一次发齐）：

    https://gitee.com/siwpan/superengine/releases/tag/v0.1.2

获取优先级（三者取其一，均做 sha256 校验）：

1. **本地缓存** ``scripts/vendor/`` —— 已下载且哈希命中的 wheel（离线可用）；
2. **Gitee API**（token 路径）—— ``GITEE_TOKEN`` 环境变量；
   Gitee 附件对非浏览器匿名下载返回 401（issue I1HSMI），v5 API 匿名限流，
   所以 API 路径**必须**带 token。三步：releases 列表按 tag 匹配 →
   attach_files 列附件 → 逐个 download；
3. **本地目录兜底** —— ``--from-dir`` 或环境变量 ``SUPERENGINE_WHEELS_DIR``
   指向已解包的发行版目录（如 superengine 仓的 ``dist_bundle/``），
   供本机开发用；CI 不走此路径（匿名 clone 没有它），缺 token 即 fail loud。

用法
----
    python scripts/fetch_engine_wheels.py                    # 缓存 → API
    python scripts/fetch_engine_wheels.py --from-dir ../superengine/dist_bundle
    python scripts/fetch_engine_wheels.py --tag v0.1.2       # 换发行版

之后安装（wheel 形态的 superengine 不带 configs，装配配置由 backroom 自持）：

    pip install scripts/vendor/*.whl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "scripts" / "vendor"

OWNER, REPO = "siwpan", "superengine"
DEFAULT_TAG = "v0.1.2"
API = f"https://gitee.com/api/v5/repos/{OWNER}/{REPO}"

#: 权威哈希表 —— 与发行版附件逐字节核对；换发行版（tag）时必须同步更新本表
WHEEL_HASHES: dict[str, str] = {
    "superengine-0.1.2-py3-none-any.whl":
        "56d44932d5e3d4c64eac4b9ef29a99d4cff95b56c498622fe3b0c96c7e022f8c",
    "worldbuilder-1.0.1-py3-none-any.whl":
        "cccc16abb035a27dc708bd2e5b3417aef4ce4705c590bc04557fcd4f23e226c5",
    "3dworld-0.9.13-py3-none-any.whl":
        "fd3c9e1d6106f9b77b237761936ab3cdf125f7afacc50e9eb6167882f65bbff8",
}


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _api_get(url: str, token: str | None) -> bytes:
    """GET 一个 URL；API 路径带 token（附件下载接口匿名即 401）。"""
    if token:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}access_token={token}"
    req = urllib.request.Request(url, headers={"User-Agent": "backroom-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def from_vendor() -> dict[str, Path]:
    """优先级 1：本地缓存里哈希命中的 wheel。"""
    got = {}
    if VENDOR.is_dir():
        for name, digest in WHEEL_HASHES.items():
            p = VENDOR / name
            if p.is_file() and sha256_of(p.read_bytes()) == digest:
                got[name] = p
    return got


def from_dir(src: Path) -> dict[str, Path]:
    """优先级 3：指定目录里哈希命中的 wheel（本机开发兜底），命中即入缓存。"""
    got = {}
    for name, digest in WHEEL_HASHES.items():
        p = src / name
        if p.is_file():
            if sha256_of(p.read_bytes()) != digest:
                print(f"[warn] {name} 哈希不符（期望 {digest[:12]}…），拒绝使用")
                continue
            VENDOR.mkdir(parents=True, exist_ok=True)
            out = VENDOR / name
            if not out.is_file():
                out.write_bytes(p.read_bytes())
            got[name] = out
    return got


def from_gitee(tag: str, token: str) -> dict[str, Path]:
    """优先级 2：Gitee 发行版附件（token 路径）。"""
    rels = json.loads(_api_get(f"{API}/releases?per_page=50", token))
    release = next((r for r in rels if r.get("tag_name") == tag), None)
    if release is None:
        raise SystemExit(f"[fetch] {OWNER}/{REPO} 没有 tag 为 {tag} 的发行版")
    files = json.loads(
        _api_get(f"{API}/releases/{release['id']}/attach_files", token))
    VENDOR.mkdir(parents=True, exist_ok=True)
    got = {}
    for name, digest in WHEEL_HASHES.items():
        att = next((a for a in files if a.get("name") == name), None)
        if att is None:
            raise SystemExit(f"[fetch] 发行版 {tag} 缺附件 {name} —— 发版不完整")
        data = _api_get(att["browser_download_url"], token)
        if sha256_of(data) != digest:
            raise SystemExit(f"[fetch] {name} 下载后 sha256 不符 —— 疑似附件被重传，"
                             "请核对发行说明并更新 WHEEL_HASHES")
        out = VENDOR / name
        out.write_bytes(data)
        got[name] = out
        print(f"[fetch] {name}  ←  {tag} 附件（sha256 OK）")
    return got


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="从 superengine 发行版附件获取引擎 wheel")
    ap.add_argument("--tag", default=DEFAULT_TAG, help="发行版 tag（默认 %(default)s）")
    ap.add_argument("--from-dir", default=os.environ.get("SUPERENGINE_WHEELS_DIR"),
                    help="本地发行版目录兜底（或环境变量 SUPERENGINE_WHEELS_DIR）")
    args = ap.parse_args(argv)

    cached = from_vendor()
    missing = set(WHEEL_HASHES) - set(cached)
    if cached:
        print(f"[fetch] 本地缓存命中 {len(cached)}/{len(WHEEL_HASHES)}")

    if missing:
        token = os.environ.get("GITEE_TOKEN")
        if token:
            got = from_gitee(args.tag, token)
            cached.update({k: v for k, v in got.items() if k in missing})
            missing = set(WHEEL_HASHES) - set(cached)

    if missing and args.from_dir:
        got = from_dir(Path(args.from_dir))
        cached.update({k: v for k, v in got.items() if k in missing})
        missing = set(WHEEL_HASHES) - set(cached)

    if missing:
        print("[fetch] FAIL —— 以下 wheel 缺失：")
        for name in sorted(missing):
            print(f"  - {name}")
        print("修复路径（按序）：")
        print(f"  1. 设 GITEE_TOKEN 环境变量后重跑（从 Gitee {args.tag} 附件下载）")
        print("  2. 或 --from-dir 指向本机已解包的发行版目录（如 superengine/dist_bundle）")
        return 1

    print("[fetch] OK —— 全部 wheel 就绪：")
    for name, p in sorted(cached.items()):
        print(f"  {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
