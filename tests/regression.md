# 回归测试记录（lake_guard）

## R1 登记铁律回归
- 日期：2026-12-02
- 内容：manifest 缺 sha256/缺 size/域非 dict 均识破；registry 缺字段、内嵌物理内容（违反媒体引用化）、>2MB 声明物理在仓均识破；ledger 坏行与非法指纹识破。
- 结果：通过（unittest 26 项全绿）。

## R2 三账对账回归
- 日期：2026-12-02
- 内容：registry 条目指向未登记域 ReconcileError；ledger 路径不在 manifest 登记中 ReconcileError；三账齐全对账平。
- 结果：通过。

## R3 封印篡改现形回归
- 日期：2026-12-02
- 内容：seal 后报告被改动 verify 必须 TamperError 现形；未封印 seal/verify 报错；封印往返一致。
- 结果：通过。
