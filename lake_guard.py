# -*- coding: utf-8 -*-
"""数据湖登记对账守卫（datalake-whitepaper 工具化件，MIT）。

把白皮书「四条登记铁律」中可机器执行的部分长成校验器：
登记先行（manifest 结构）、媒体引用化（registry 条目 rel_path+size+sha256）、
指纹全量（sha256 格式）、三账对账（manifest/registry/ledger 互证）。
全程只读登记数据，safe_mode 拒绝写操作；seal/verify 提供对账报告篡改现形。

本工具只校验登记数据，不触碰任何物理媒体文件；
白皮书正文与官网白皮书库内容不因本工具改变。
"""

import csv
import hashlib
import hmac
import io
import json
import os
import re


class LakeError(Exception):
    """数据湖守卫基础异常。"""


class ManifestError(LakeError):
    """MANIFEST-LAKE.json 结构不符合登记规范。"""


class RegistryError(LakeError):
    """MEDIA-REGISTRY.json 条目不符合媒体引用化铁律。"""


class LedgerError(LakeError):
    """HASH-LEDGER.csv 行格式不符合账本规范。"""


class ReconcileError(LakeError):
    """三账对账不平。"""


class TamperError(LakeError):
    """封印校验失败：对账报告在 seal 之后被改动。"""


SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MEDIA_THRESHOLD = 2 * 1024 * 1024  # >2MB 媒体必须引用化


def _load_json(path, err_cls):
    if not os.path.exists(path):
        raise err_cls("登记文件不存在: %s" % path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except ValueError as exc:
        raise err_cls("登记文件损坏 %s: %s" % (path, exc))


class LakeGuard:
    """数据湖登记对账守卫：三账校验 + 对账报告封印。"""

    def __init__(self, safe_mode=True):
        self.safe_mode = safe_mode
        self._report = None
        self._seal = None

    # ---- 一账：MANIFEST-LAKE ----
    def check_manifest(self, manifest):
        """manifest 须为 {域: {资产名: 条目}} 两层结构，条目含 size 与 sha256。"""
        problems = []
        if not isinstance(manifest, dict) or not manifest:
            raise ManifestError("manifest 须为非空 dict")
        for domain, assets in manifest.items():
            if not isinstance(assets, dict):
                problems.append("域 %s 不是 dict" % domain)
                continue
            for name, entry in assets.items():
                if not isinstance(entry, dict):
                    problems.append("%s/%s 条目不是 dict" % (domain, name))
                    continue
                if "sha256" not in entry or not SHA256_RE.match(str(entry["sha256"])):
                    problems.append("%s/%s sha256 缺失或格式非法" % (domain, name))
                if "size" not in entry:
                    problems.append("%s/%s 缺 size" % (domain, name))
        return problems

    # ---- 二账：MEDIA-REGISTRY ----
    def check_media_registry(self, registry):
        """媒体登记条目须有 rel_path/size/sha256；>2MB 条目必须是引用（不带 content 字段）。"""
        problems = []
        if not isinstance(registry, dict):
            raise RegistryError("registry 须为 dict")
        entries = registry.get("entries", registry)
        if not isinstance(entries, dict):
            raise RegistryError("registry.entries 须为 dict")
        for name, entry in entries.items():
            if not isinstance(entry, dict):
                problems.append("%s 条目不是 dict" % name)
                continue
            for field in ("rel_path", "size", "sha256"):
                if field not in entry:
                    problems.append("%s 缺 %s" % (name, field))
            if "sha256" in entry and not SHA256_RE.match(str(entry["sha256"])):
                problems.append("%s sha256 格式非法" % name)
            if "content" in entry:
                problems.append("%s 违反媒体引用化：登记内嵌了物理内容" % name)
            if "size" in entry and isinstance(entry["size"], int) and entry["size"] > MEDIA_THRESHOLD:
                if entry.get("physical_in_repo"):
                    problems.append("%s >2MB 却声明物理文件在仓内" % name)
        return problems

    # ---- 三账：HASH-LEDGER ----
    def check_ledger(self, ledger_text):
        """CSV 账本：每行 path,sha256[,note]；sha256 须 64 位十六进制。"""
        problems = []
        reader = csv.reader(io.StringIO(ledger_text))
        for lineno, row in enumerate(reader, 1):
            if not row or (len(row) == 1 and not row[0].strip()):
                continue
            if len(row) < 2:
                problems.append("第 %d 行列数不足" % lineno)
                continue
            if not SHA256_RE.match(row[1].strip().lower()):
                problems.append("第 %d 行 sha256 非法" % lineno)
        return problems

    # ---- 对账 ----
    def reconcile(self, manifest, registry, ledger_paths):
        """三账互证：registry 条目须落在 manifest 已登记域内；ledger 须覆盖文本内核路径。"""
        problems = []
        entries = registry.get("entries", registry) if isinstance(registry, dict) else {}
        for name, entry in entries.items():
            rel = str(entry.get("rel_path", ""))
            domain = rel.split("/")[0] if rel else ""
            if isinstance(manifest, dict) and manifest and domain not in manifest:
                problems.append("registry 条目 %s 指向未登记域 %s" % (name, domain))
        known = set()
        if isinstance(manifest, dict):
            for assets in manifest.values():
                if isinstance(assets, dict):
                    known.update(assets.keys())
        for path in ledger_paths:
            if known and os.path.basename(path) not in known and path not in known:
                problems.append("ledger 路径 %s 不在 manifest 登记中" % path)
        if problems:
            raise ReconcileError("对账不平: %s" % "; ".join(problems[:5]))
        return {"ok": True, "registry_entries": len(entries), "ledger_paths": len(ledger_paths)}

    # ---- 汇总 ----
    def run(self, manifest=None, registry=None, ledger_text=None, ledger_paths=None):
        report = {"manifest": [], "registry": [], "ledger": [], "ok": True}
        if manifest is not None:
            report["manifest"] = self.check_manifest(manifest)
        if registry is not None:
            report["registry"] = self.check_media_registry(registry)
        if ledger_text is not None:
            report["ledger"] = self.check_ledger(ledger_text)
        if report["manifest"] or report["registry"] or report["ledger"]:
            report["ok"] = False
        self._report = report
        self._seal = None
        return report

    # ---- 封印与篡改现形 ----
    @staticmethod
    def _key_bytes(key):
        return key if isinstance(key, bytes) else key.encode("utf-8")

    def seal(self, key):
        if self._report is None:
            raise LakeError("尚无对账报告可封印，先 run()")
        payload = json.dumps(self._report, sort_keys=True, ensure_ascii=False)
        self._seal = hmac.new(self._key_bytes(key), payload.encode("utf-8"),
                              hashlib.sha256).hexdigest()
        return self._seal

    def verify(self, key):
        if self._report is None or self._seal is None:
            raise LakeError("报告未封印，无可校验对象")
        payload = json.dumps(self._report, sort_keys=True, ensure_ascii=False)
        expect = hmac.new(self._key_bytes(key), payload.encode("utf-8"),
                          hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expect, self._seal):
            raise TamperError("对账报告在封印后被改动")
        return True
