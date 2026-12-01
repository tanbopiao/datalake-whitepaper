# -*- coding: utf-8 -*-
"""examples/demo.py：数据湖登记对账守卫演示。"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lake_guard import LakeGuard  # noqa: E402

MANIFEST = {
    "zongyuan-root": {"core.md": {"size": 1024, "sha256": "a" * 64}},
    "kunlun-assets": {"poster.png": {"size": 3 * 1024 * 1024, "sha256": "b" * 64}},
}
REGISTRY = {"entries": {
    "poster": {"rel_path": "kunlun-assets/poster.png", "size": 3 * 1024 * 1024,
               "sha256": "b" * 64},
}}
LEDGER = "core.md,%s,\n" % ("a" * 64)


def main():
    guard = LakeGuard()
    report = guard.run(manifest=MANIFEST, registry=REGISTRY, ledger_text=LEDGER)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    guard.seal("example-key")
    print("sealed & verified:", guard.verify("example-key"))


if __name__ == "__main__":
    main()
