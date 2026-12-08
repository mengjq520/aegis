---
description: 前端性能、首屏、加载、渲染、体积、缓存、webpack
alwaysApply: false
paths: **/*.vue, **/*.js, **/*.css, **/*.html
---

# 前端编码约束 — 性能

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 恒生前端性能规范.md

## 网络请求

- 【强制】按页面级路由代码分割
- 【强制】静态资源按需加载，首屏不加载非必要资源。大资源用 base64/雪碧图/WebP/IconFont

## 生产构建

- 【强制】生产代码开启压缩 + tree shaking（移除 console.log、debugger）
- 【强制】生产开启 Gzip（compression level 5-6）
- 【强制】禁止重复请求（入参+URL+出参相同）

## 代码逻辑

- 【强制】依赖最小范围引入（`import cost` 插件检查）
- 【强制】必须执行内存泄漏检测，验证记录须有检测命令与结果

## 数据处理 (Vue)

- 【强制】`data` 只放需要更新的数据
- 【强制】只请求当前界面必需数据

## 事件处理

- 【强制】页面退出时清除所有监听事件（添加必有移除）
- 【强制】退出/切换/隐藏时清理 `setTimeout`/`setInterval`/`requestAnimationFrame`
