# XBRL 元素定义（公开索引）

> input/reference — Runner 可读  
> 来源：xbrl-systemmanagement 校验规则 + DatasetFunc 注解

| IndexNo | 业务名称 | 函数 | 变更类型 |
|---------|----------|------|----------|
| 1702 | 本报告期基金份额总额 | — | 未改（联动校验） |
| 1703 | 本报告期期间总申购份额 | totalSubscriptionShare | **modify** |
| 1704 | 本报告期期间总赎回份额 | totalRedemptionShare | **modify** |
| 1705 | 本报告期期间拆分变动份额 | — | 未改（联动校验） |

## 联动校验（系统已有，本任务未新增）

```
[1702] = [1702]_本期期初 + [1703] - [1704] + [1705]
```

## 相关数据对象（名称级）

| 对象 | 用途 |
|------|------|
| tb_vouchers | 估值凭证 |
| vjk_xbrl_account | 科目方案视图 |
| tb_fundgradeinfo | 分级信息（relative_account） |
| tb_fundinfo | 产品信息（insurance_product） |
