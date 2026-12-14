---
name: principle-authorize-by-intersection
description: 需要判断某个写入或平台动作是否获准时使用。
disable-model-invocation: true
---

# Authorize By Intersection

动作获准须同时满足：用户授权、当前任务范围、所属角色与平台权限、目标对象状态允许。任一缺失即未获准，按缺失项补办或报告阻塞。

一处授权不外推到其他对象、阶段或动作；平台写入视同不可逆，授权须覆盖具体对象与动作。
