---
name: typescript-best-practices
description: TypeScript 最佳实践。在读取或编辑任意 .ts 或 .tsx 文件时使用。
paths: ["**/*.ts", "**/*.tsx"]
disable-model-invocation: true
---

# TypeScript 最佳实践

优先应用 **type-system-discipline** 原则技能。

| 规则 | 摘要 |
|------|------|
| 可辨识联合（Discriminated unions） | 使用字面量判别字段 `kind` 建模变体，使非法状态无法被表示。禁止使用全是可选字段的松散对象袋。 |
| 品牌类型（Branded types） | 通过 `& { readonly __brand: "X" }` 为原始类型附加品牌标记，防止混用。在边界处一次性完成校验。品牌必须来自执行校验的类型守卫（`input is AgentId`），严禁使用 `as`。 |
| 构造式建模（Constructive modeling） | 从数据结构本身杜绝非法值的构造。非空列表用 `[T, ...T[]]`，偶数长度列表用 `[T, T][]`，范围用 `start` 加 `duration`。不要依赖运行时守卫，也不要空想不存在的细化类型（refinement types）。 |
| 最简全备类型（Simplest total type） | 只要所有操作都保持全备（total），就继续使用 `T[]`。仅当宽松类型迫使你使用 `!`、类型断言或抛出“理论上不会发生”的异常时，才收紧为 `NonEmpty<T>`。 |
| 用 `unknown` 替代 `any` | 外部数据统一标为 `unknown`。 |
| Schema 优先于手写守卫 | 在逐属性手写类型守卫之前，优先使用仓库中的运行时 Schema 库，并从 Schema 推导类型（例如 `z.infer`）。 |
| 禁止 `as` 断言 | 每一个 `as` 都是埋下的运行时崩溃隐患。仅在校验通过后才进行断言。 |
| 窄化优先级（Narrowing hierarchy） | 判别字段 `switch` > `in` 运算符 > `typeof`/`instanceof` > 自定义类型守卫 > `as`。 |
| 类型守卫（Type guards） | 必须真正校验所声明的契约。虚假的类型守卫比 `as` 更危险，因为它把缺陷藏在看似安全的函数名背后。命名遵循 `isX` 或 `hasX`。 |
| 穷尽性检查（Exhaustiveness） | 在 `default` 分支内联 `const _exhaustive: never = x;`，确保新增变体时编译器直接报错。 |
| 用 `satisfies` 替代 `as` | 既能校验值是否符合类型约束，又不会拓宽字面量类型。 |
| 边界校验（Boundary validation） | 在数据传入系统边界时立即解析为具名领域类型。`Record<string, unknown>`（无论何种写法）只允许停留在解析边界处，内部代码直接信任领域类型。参见 **boundary-discipline** 原则技能。 |
| 从既有类型推导（Schema-derived types） | 声明新接口前，优先使用 `Pick` / `Omit` / `Parameters` / `ReturnType` / `Awaited` / `typeof`。 |
| 对象参数（Object args） | 优先传参对象而非位置参数，使参数顺序具备自文档化能力。热点路径（逐帧渲染、分词器、解析器）除外。 |
| 真实测试（Real tests） | 能真实运行的就不要 Mock。优先使用框架原生测试基础设施并开启泄漏/资源释放检查，UI 需在真实构建产物中验证。仅 Mock 本地无法运行的部分。 |
| 结构化遥测（Structured telemetry） | 优先使用带足够上下文的结构化日志诊断信息，确保仅凭单个 ID 即可排查问题。发布代码中禁止残留 `console.log`。 |

示例：`references/patterns.md`。