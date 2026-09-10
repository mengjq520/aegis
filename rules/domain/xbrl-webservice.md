---
description: xbrl-webservice、SOAP、外部报送协议
alwaysApply: false
---

# xbrl-webservice

未写出的不是闸门。

- 【强制】禁止在本模块实现报送编排业务。
- 【强制】禁止手改生成的 JAX-WS 类，除非任务明确要求更新协议产物。
- 【强制】`xbrl-reportsubmission` 的入参或返回需要适配外部报送平台时，必须先核对本模块 SOAP 方法签名是否需要同步映射，禁止直接改生成类。
