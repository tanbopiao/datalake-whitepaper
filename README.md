# ZONGYUAN-ROOT · 数据湖持久层白皮书

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
**LOCAL-PERSIST-DATA-LAKE V2.0 架构规范**

> Ω₀⊂⊙∞⊂Ω | DID-BR-000002 | 2026-09-30 首版 / 2026-10-21 白皮书提炼

> 本白皮书从 ZONGYUAN-ROOT 仓库 `DATA-LAKE-PERSIST/`（基准资产）提炼，遵循「元极恒一」治理规范：基准只读、衍生独立建库。

---

## 1. 要解决什么问题

自治系统的持久资产有三类失效模式：

1. **媒体黑洞** — 大体积媒体被推进 Git，仓库膨胀至数百 MB，clone 瘫痪
2. **孤儿文件** — 文件存在但没有登记：无指纹、无来源、无法确权
3. **账本脱节** — 索引、哈希账本、媒体登记三处各自演化，对不上账

数据湖持久层的回答：**媒体文件不进 Git，进湖登记；文本内核推多副本 Git；三者用 SHA256 指纹闭环对账。**

## 2. 六层架构

| 层 | 用途 | 内容 |
|---|---|---|
| 00-raw | 原始采集/上传层 | 原始镜像、原始上传、未处理素材 |
| 01-curated | 整理层 | 去重、清洗、分类后数据 |
| 02-refined | 成品层 | 确权资产、锁档文档、成品包 |
| 03-index | 索引层 | MANIFEST-LAKE.json、目录清单 |
| 04-media-registry | 媒体登记层 | MEDIA-REGISTRY.json（仅引用+指纹，不存文件） |
| 05-ledger | 账本层 | HASH-LEDGER 联动、确权指纹 |

## 3. 四条登记铁律

1. **登记先行** — 每次新资产归档，先登记 `03-index/MANIFEST-LAKE.json`（或追加 media 域）
2. **媒体引用化** — 资产 >2MB：物理文件只存本地媒体池（`LOCAL-PERSIST-MEDIA/<域>/`），Git 内仅登记 `rel_path + size + sha256`
3. **文本双副本** — 文本内核（索引/清单/账本）同步追加 HASH-LEDGER.csv，推送 Gitee+GitHub 双副本
4. **指纹全量** — 每个资产 sha256 全量计算，登记于 MEDIA-REGISTRY.json

## 4. 实测规模（2026-09-30 锁档）

| 域 | 文件数 | 体积 |
|---|---|---|
| unified-image-archive | 265 | 228.6 MB |
| zongyuan-root | 44 | 82.7 MB |
| kunlun-assets | 33 | 52.0 MB |
| zongyuan-total（含网站备份） | 7 | 16.7 MB |
| zongyuan-governance | 5 | 0.8 MB |
| frontier-tech-page | 2 | 0.2 MB |
| **合计** | **356** | **380.9 MB** |

其中媒体登记层覆盖 1196+ 文件 / 1280+ MB（kunlun-drama 域 1096 文件 1218 MB 全部为「登记引用、物理不进 Git」模式）——正是这条规则让主 Git 仓保持轻量。

## 5. 与治理内核的关系

- **只读锁档**：固化资产 RO-444，与「元极恒一」基准只读铁律同构
- **哈希账本**：`05-ledger/` 与主仓 `HASH-LEDGER.csv` 联动，构成 Merkle 式证据链
- **多副本分发**：文本内核 → Git 多平台；媒体 → 本地池；确权 → 登记层引用。三层各走最优通道

## 6. 可复用的设计模式

任何需要「大文件 + 可确权 + Git 友好」的项目都可套用此模式：

```
project/
├── repo/                  # Git 仓：代码 + 文本内核 + 登记文件（轻量）
│   ├── 03-index/MANIFEST-LAKE.json
│   ├── 04-media-registry/MEDIA-REGISTRY.json   # rel_path+size+sha256
│   └── 05-ledger/HASH-LEDGER.csv
└── media-pool/            # 本地/对象存储：物理媒体（gitignore）
    └── <domain>/...
```

要点：**登记文件进 Git，物理文件出 Git，双方靠 sha256 对账。**

## 7. 来源

- 基准：[ZONGYUAN-ROOT](https://atomgit.com/zongyuangen/ZONGYUAN-ROOT) `DATA-LAKE-PERSIST/`（README、MANIFEST-LAKE.json、MEDIA-REGISTRY-V2.json、LAKE-LEDGER）
- 关联作品：[AxiomKit](https://atomgit.com/zongyuangen/AxiomKit) · [yuanji-agent-stack](https://atomgit.com/zongyuangen/yuanji-agent-stack) · [TruthLedger](https://atomgit.com/zongyuangen/TruthLedger) · [NodeHub](https://atomgit.com/zongyuangen/NodeHub) · [SimBench](https://atomgit.com/zongyuangen/SimBench)
- 许可：CC-BY-4.0（文档）
---

> **种子档归一**（2026-11-03 谳定）：本仓原随附的 `YUANSHEN-SEED.md` / `YUANSHEN-SEED.json` 已归一至 [Replicore 种子正仓](https://github.com/tanbopiao/Replicore)，正本唯一，本仓不再另存副本。

---

## 8. 配套工具：数据湖登记对账守卫（lake_guard）

四条登记铁律的可机器执行版——**登记数据校验器**，不是把白皮书代码化：

- **登记先行**：`check_manifest` 校验 MANIFEST-LAKE.json 两层结构与条目字段（size＋sha256）
- **媒体引用化**：`check_media_registry` 识破登记内嵌物理内容、>2MB 声明物理在仓
- **指纹全量**：全部 sha256 字段按 64 位十六进制格式校验
- **三账对账**：`reconcile` 互证 manifest / MEDIA-REGISTRY / HASH-LEDGER，指向未登记域或账本路径不在册即 `ReconcileError`
- **封印现形**：对账报告 HMAC 封印（seal/verify），封后改动 `TamperError` 现形；safe_mode 只读

### 术语映射

| 道统语义 | 工程语义 |
| --- | --- |
| 登记先行 | MANIFEST 结构与字段校验（check_manifest） |
| 媒体引用化 | 登记只存 rel_path+size+sha256，内嵌内容即违规 |
| 指纹全量 | sha256 64 位十六进制格式校验 |
| 三账对账 | manifest/registry/ledger 互证（reconcile） |
| 对账封印 | 报告 HMAC 封印，篡改现形（TamperError） |

### 快速开始

```bash
python3 datalake_whitepaper_cli.py self   # 6 项自检
python3 datalake_whitepaper_cli.py demo   # 三账对账演示
python3 -m unittest discover -v           # 26 项测试
```

### 仓库内容（六件套）

- `lake_guard.py`：登记对账守卫核心（三账校验＋reconcile＋封印现形，stdlib only）
- `test_lake_guard.py`：单元测试（26 项）
- `datalake_whitepaper_cli.py`：CLI（`self` 自检 6 断言 / `demo` 演示）
- `examples/demo.py`：可运行示例
- `tests/regression.md`：回归测试记录
- 白皮书正文与白皮书库（`whitepaper-library/`）保持原样，不因工具改变

---

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">火斗云智AIOS · 官网</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">更多作品 · 门面导航</a>
</p>

<p align="center"><sub>Portal links auto-appended · 只增不覆盖 · Powered by 火斗云智AIOS</sub></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is datalake-whitepaper?**
ZONGYUAN-ROOT · 数据湖持久层白皮书 (datalake-whitepaper) — 自治系统的持久资产有三类失效模式：. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

## Agent 一键接入

```bash
python3 datalake_whitepaper_cli.py self   # 6 项自检
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
