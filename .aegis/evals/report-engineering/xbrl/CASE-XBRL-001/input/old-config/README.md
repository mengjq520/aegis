# 原配置（变更前）

本 Case **不涉及**报表模板或 XBRL taxonomy 配置变更。

变更前取数特征（baseline commit `fc36db9aaa`）：

- [1703]/[1704] 经 `DatasetFunc.totalSubscriptionShare` / `totalRedemptionShare`
- 估值 6 路径：经 `vjk_xbrl_account` 取科目后查 `tb_vouchers`
- 总层面硬编码科目前缀 `4001.01`

Runner 通过 `baseline/baseline.yaml` 恢复业务仓后自行阅读 baseline 代码，**不得**读取 `expected/`。
