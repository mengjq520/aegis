---
description: Vue、JavaScript、CSS、HTML、template、props、样式、class 命名
alwaysApply: false
paths: **/*.vue, **/*.js, **/*.mjs, **/*.css, **/*.scss, **/*.less, **/*.html, **/*.htm
---

# 前端编码约束

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 恒生前端编码规范.md

## Vue

### 组件

- 【强制】组件名必须是多个单词（`UserCard` 非 `Card`），根元素用 PascalCase
- 【强制】`props` 必须定义类型、默认值和验证
- 【强制】`props` 禁止直接修改，用 `emit` 或 computed
- 【强制】`v-for` 必须配合 `:key`，Key 用唯一 ID（非 index）
- 【强制】禁止 `v-for` 与 `v-if` 同级使用（v-for 优先级高会导致性能浪费）

### 模板

- 【强制】禁止在模板中使用复杂 JavaScript 表达式

### 样式 (Scoped CSS)

- 【强制】组件样式必须用 `scoped` 或 CSS Modules

### 生命周期

- 【强制】数据请求在 `mounted`（客户端）或 `created`（SSR）中发起
- 【强制】事件监听在 `mounted` 中添加，`beforeDestroy`/`unmounted` 中移除

### Vuex / Pinia (状态管理)

- 【强制】异步操作在 actions 中完成，mutations 只同步操作

## JavaScript

### 变量与类型

- 【强制】用 `const` 声明常量，`let` 声明变量，禁用 `var`
- 【强制】禁止未使用的变量和函数参数
- 【强制】字符串用单引号（`'hello'`）。模板字符串用反引号。

### 函数

- 【强制】函数参数不超过 5 个，多参数用对象传参
- 【强制】除需要 `this` 绑定或 generator 外，必须用箭头函数

### 比较与条件

- 【强制】必须使用 `===` 和 `!==`，禁止 `==` 和 `!=`
- 【强制】条件判断使用显式比较（`if (name !== '')` 而非 `if (name)`）

### 模块

- 【强制】使用 ES6 模块语法 `import`/`export`
- 【强制】禁止 `import * as` 通配符导入
- 【强制】所有 `import` 放文件顶部

### 循环

- 【强制】禁止在循环中声明函数

### 错误处理

- 【强制】异步操作必须处理错误（Promise 加 `.catch()` 或 try-catch）

### 格式

- 【强制】语句结尾加 `;`
- 【强制】对象/数组的最后一个元素后加逗号（trailing comma）

## CSS

### 选择器与命名

- 【强制】class 命名使用中划线分隔（`list-item`），禁止下划线、驼峰
- 【强制】禁止标签选择器（覆盖第三方库除外）
- 【强制】禁止使用 id 选择器（因为 id 是唯一的，不便复用）

### 属性顺序与格式

- 【强制】颜色值用小写，用缩写（`#fff` 不用 `#ffffff`，`rgba(0,0,0,0.5)` 不用 `rgb()`+`opacity`）
- 【强制】0 后不加单位（`margin: 0` 不用 `0px`）
- 【强制】四向同值必须用缩写（`padding: 0 12px` 而非四个方向分别写）
- 【强制】禁止 `!important`（覆盖第三方库除外）

## HTML/Template

### 通用语法

- 【强制】缩进用两个空格，禁止 Tab
- 【强制】嵌套元素缩进一次（两空格），同层级一致
- 【强制】HTML 标签和属性必须小写
- 【强制】属性值双引号包裹（`class="foo"`），禁用单引号
- 【强制】标签必须闭合（自闭合用 `<br />`）
- 【强制】特殊符号用 HTML 实体（`&amp;` `&copy;` `&yen;` `&reg;` `&gt;` `&lt;`）
- 【强制】td/th 在 tr 内，li 在 ul/ol 内
- 【强制】ul/ol 直接子元素只能是 li
- 【强制】行内元素内不可用块级元素
- 【强制】img 必须有 alt 属性；a 标签必须有 href 属性（无跳转用 `javascript:void(0)`）

### <do> 模板语法

- 【强制】缩进同 HTML：嵌套缩进两空格
- 【强制】if/elif/else 语句结束带 `</do>`；for 结束后带 `</do>`
- 【强制】标签不混用单双引号（统一双引号）
- 【强制】同类型标签不使用不同的属性名（保持一致性）
