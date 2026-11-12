# 核心业务对象与权威归属（深度版）

> 表名来自 mapper/XML 命中；权威归属为分析判断，无正式主数据制度时保留 `OWNERSHIP_UNCONFIRMED`。

## 1. 对象清单

| 对象 | 关键表/类型 | 权威上下文 | 生产方 | 消费方 | 状态 |
|---|---|---|---|---|---|
| 实例主数据 | `txbrl_instancebase` | BC-XBRL | xbrl-xbrl | validate/report/submit 编排 | OWNERSHIP_UNCONFIRMED |
| 实例明细 | `txbrl_instance_detail` (+ log) | BC-XBRL | 手工保存 + CalcApi 回写 | report 导出、validate 读 | 计算值来源跨 FINIDX |
| 实例目录/上下文 | `txbrl_instance_directory` / `txbrl_instance_context` | BC-XBRL | 生成实例时 | 计算范围、校验章节 | OK 倾向本域 |
| 模板/元素 | `txbrl_template_*` / `txbrl_element_*` / `txbrl_catalog_info` | BC-XBRL | xbrl-xbrl | report/validate | OWNERSHIP_UNCONFIRMED |
| 自动报告任务 | `txbrl_auto_report_task` / `log` | BC-XBRL | AutoReportJob | 运维监控 | OK 倾向本域 |
| 校验规则/结果 | `TSC_CHECK_RULE` / `TSC_CHECK_RESULT` / engine/condition | BC-VALIDATE | validate | 门户/报送前质检 | OK 倾向本域 |
| 预检项/结果 | `TSC_PRECHECKITEM` / `TSC_PRECHECKRESULT` | BC-VALIDATE | PreCheckApi | 报送前 | OK 倾向本域 |
| 指标/数据集 | `TSI_INDEX*` / `TSI_DATA_*` / `TSI_DIM_INFO` | BC-FINIDX | financeindex | xbrl Calculate、validate 自定义检查 | OK 倾向本域 |
| 系统参数 | `ts_system_param` | BC-MID SysMgmt | SystemParamApi | 全平台 | OK 倾向本域 |
| 产品主数据 | `tb_fundinfo` 等 | BC-MID basicdata | FundInfoApi | etl/xbrl/validate/fin | OWNERSHIP_UNCONFIRMED |
| ETL 作业元数据 | `tsd_etl_*` / `tf_etldb` / `tsd_transform_*` | BC-MID etl | Etl*Api | 调度与监控 | OK 倾向本域 |
| 比对会话 | `XBRL_COMPARE*` | BC-MID compare | compare + Python | web-moduleapp | 契约待确认 |
| 证书 | `txbrl_cer_base` | BC-SIGN | sign | SignApi | OK 倾向本域 |
| 报送回执 | 报送日志（xbrl 侧 atom）+ 监管响应 | BC-SUBMIT + 外部 | SubmitApi | 实例报送状态 | 外部权威 |

## 2. 跨域写路径（ANALYSIS）

1. **计算**：XBRL `CalculateServiceImpl` → FINIDX `CalcApi` → 写回 `txbrl_instance_detail`  
2. **校验**：VALIDATE 读实例表 → 写 `TSC_CHECK_RESULT` → 更新实例检查状态  
3. **导出**：REPORT **直读** 实例/模板表（无 xbrl-xbrl-api）→ 生成文件  
4. **报送**：XBRL 打包 → SUBMIT SOAP → 回写报送状态/日志  
5. **ETL**：抽取外部库 → 落地业务表 / 转换步骤 → 可选触发复核  

## 3. 风险点

- REPORT 与 XBRL **共享表直读** → 无 RPC 契约约束，变更耦合高  
- 指标结果落在实例明细 → FINIDX 无独立「实例指标快照」权威表（至少主链如此）  
- SUBMIT 无业务库 → 审计轨迹依赖调用方日志 + 监管侧  

## 4. 证据

各域深度 MD；mapper 频次统计（xbrl-xbrl）；validate/financeindex/report/etl/systemmanagement/sign 深挖报告。
