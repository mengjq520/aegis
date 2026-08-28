---
description: Vue 组件、props、emit、template、slot、生命周期、v-for、v-if
alwaysApply: false
paths: **/*.vue
---

# 前端编码约束 — Vue

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 恒生前端编码规范.md §4.3, §4.5

## 组件

- 【强制】组件名必须是多个单词（`UserCard` 非 `Card`），根元素用 PascalCase
- 【强制】`props` 必须定义类型、默认值和验证
- 【强制】`props` 禁止直接修改，用 `emit` 或 computed
- 【强制】`v-for` 必须配合 `:key`，Key 用唯一 ID（非 index）
- 【强制】禁止 `v-for` 与 `v-if` 同级使用（v-for 优先级高会导致性能浪费）

## 模板

- 【强制】禁止在模板中使用复杂 JavaScript 表达式

## 样式 (Scoped CSS)

- 【强制】组件样式必须用 `scoped` 或 CSS Modules

## 生命周期

- 【强制】数据请求在 `mounted`（客户端）或 `created`（SSR）中发起
- 【强制】事件监听在 `mounted` 中添加，`beforeDestroy`/`unmounted` 中移除

## Vuex / Pinia (状态管理)

- 【强制】异步操作在 actions 中完成，mutations 只同步操作
