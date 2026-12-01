# -*- coding: utf-8 -*-
"""datalake-whitepaper CLI：self 自检 + demo 演示。"""

import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))

from lake_guard import LakeGuard  # noqa: E402

MANIFEST = {
    "zongyuan-root": {"core.md": {"size": 1024, "sha256": "a" * 64}},
    "kunlun-assets": {"poster.png": {"size": 3 * 1024 * 1024, "sha256": "b" * 64}},
}
REGISTRY = {"entries": {
    "poster": {"rel_path": "kunlun-assets/poster.png", "size": 3 * 1024 * 1024,
               "sha256": "b" * 64},
}}
LEDGER = "core.md,%s,\nindex.json,%s,\n" % ("a" * 64, "c" * 64)


def cmd_self():
    """6 项自检断言，全过返回 0。"""
    g = LakeGuard()
    # 1. 三账齐全通过
    assert g.run(manifest=MANIFEST, registry=REGISTRY, ledger_text=LEDGER)["ok"], "A1 合法三账未通过"
    # 2. 指纹格式非法被识破
    bad_m = {"d": {"f": {"size": 1, "sha256": "xyz"}}}
    assert any("sha256" in p for p in g.check_manifest(bad_m)), "A2 非法指纹未识破"
    # 3. 登记内嵌物理内容被识破（媒体引用化铁律）
    bad_r = {"entries": {"x": {"rel_path": "d/x", "size": 10, "sha256": "a" * 64,
                               "content": "RAW"}}}
    assert any("引用化" in p for p in g.check_media_registry(bad_r)), "A3 内嵌内容未识破"
    # 4. 账本坏行被识破
    assert g.check_ledger("f.txt,nothash,\n"), "A4 账本坏行未识破"
    # 5. 对账不平现形
    ghost = {"entries": {"x": {"rel_path": "ghost/x", "size": 1, "sha256": "a" * 64}}}
    try:
        g.reconcile(MANIFEST, ghost, [])
        raise AssertionError("A5 对账不平未现形")
    except Exception as exc:
        assert type(exc).__name__ == "ReconcileError", "A5 异常类型不符"
    # 6. 封印-篡改现形
    g.run(manifest=MANIFEST)
    g.seal("self-key")
    assert g.verify("self-key"), "A6 封印往返失败"
    g._report["ok"] = False
    try:
        g.verify("self-key")
        raise AssertionError("A6 篡改未现形")
    except Exception as exc:
        assert type(exc).__name__ == "TamperError", "A6 异常类型不符"
    print("self 6/6 ok")
    return 0


def cmd_demo():
    g = LakeGuard()
    report = g.run(manifest=MANIFEST, registry=REGISTRY, ledger_text=LEDGER)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    g.seal("demo-key")
    print("sealed:", g.verify("demo-key"))
    return 0


def main():
    if len(sys.argv) < 2:
        print("usage: %s {self|demo}" % sys.argv[0])
        return 2
    if sys.argv[1] == "self":
        return cmd_self()
    if sys.argv[1] == "demo":
        return cmd_demo()
    print("unknown command: %s" % sys.argv[1])
    return 2


if __name__ == "__main__":
    sys.exit(main())
