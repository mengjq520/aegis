# TypeScript 模式

`SKILL.md` 中每条规则的代码示例。底层原则与语言无关。参见 **type-system-discipline** 和 **boundary-discipline** 原则技能。

## 品牌类型

为原始类型添加品牌标识，防止混用。在边界处校验一次，下游代码即可直接信任该类型。

```ts
type AgentId = string & { readonly __brand: "AgentId" };

function isAgentId(input: string): input is AgentId {
  return isUUID(input);
}

function parseAgentId(input: string): AgentId {
  if (!isAgentId(input)) throw new Error(`Invalid agent id: ${input}`);
  return input;
}

function focusAgent(id: AgentId): void {
  /* input is trusted */
}
```

统一采用 `readonly __brand: 'X'` 结构，不要另造约定。

## 可辨识联合类型

使用字面量判别字段对变体建模。所有变体共享同一字段名，且各自取值唯一，从而在类型层面杜绝非法组合。

```ts
// Don't. Boolean + optionals lets contradictory states exist.
type DiffState = { loading: boolean; diff?: GitDiff; error?: string };

// Do. Only valid states exist.
type DiffState =
  | { kind: "loading" }
  | { kind: "ready"; diff: GitDiff }
  | { kind: "error"; error: string };
```

选定一个判别字段名（`kind`、`type`、`tag`）并保持全局一致。

## 构造式建模

直接用全部合法的组件构造类型，而不是先定义宽松类型再用运行时检查去约束。

非空数组，通过可变长元组表示：

```ts
type NonEmpty<T> = [T, ...T[]];

// Don't: T[] plus a length check every caller must repeat
function pickWinner(entries: string[]): string {
  if (entries.length === 0) throw new Error("no entries");
  return entries[Math.floor(Math.random() * entries.length)];
}

// Do: an empty value of the type can't exist
function pickWinner(entries: NonEmpty<string>): string {
  return entries[Math.floor(Math.random() * entries.length)];
}
```

当传入普通 `T[]` 时，使用守卫收窄一次，此后该约束便会随类型传递：

```ts
const isNonEmpty = <T>(arr: T[]): arr is NonEmpty<T> => arr.length > 0;
```

偶数长度数组，用成对元组表示：

```ts
type Pairs<T> = [T, T][];
```

时间范围，用起点加持续时间表示：

```ts
// Don't: a comment holds the invariant
type TimeRange = { start: Date; end: Date }; // start <= end

// Do: a negative range can't be written; derive end when needed
type TimeRange = { start: Date; durationMs: number };
```

让 `durationMs` 保持为普通数字。仅当存在把普通数字误传给持续时间参数的隐患时，才按「品牌类型」为其加标，不要机械套用。选择能让非法状态无法构造的表示方式，再在其上提供所需的读取接口（如 `pairs.flat()`、`rangeEnd()` 辅助函数）。

## 最简全类型

不要过度收紧所有类型。当对数据的所有操作都是全操作（total）时，保留 `T[]` 即可：

```ts
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0); // [] is 0, fine
```

只有当宽松类型迫使调用方在消费处撒谎时才收紧。典型信号包括 `!`、`arr[0] as T`，以及“绝不可能发生”之类的 `throw`：

```ts
// Don't: partiality smuggled past the compiler
function newestSession(sessions: Session[]): Session {
  return sessions.at(0)!;
}

// Do: strengthen the input; the assertion disappears
function newestSession(sessions: NonEmpty<Session>): Session {
  return sessions[0];
}
```

将返回值放宽为 `Session | undefined` 是另一种全类型签名方案。

## 优先使用 `unknown` 而非 `any`

外部数据一律视为 `unknown`，先收窄再使用。

```ts
// Don't
function handle(input: any) {
  return input.foo.bar;
}

// Do
function handle(input: unknown) {
  if (typeof input === "object" && input !== null && "foo" in input) {
    // narrowed; compiler verifies access
  }
}
```

外部数据源包括 RPC 载荷、`JSON.parse`、`postMessage`、IPC、文件内容、环境变量和数据库查询结果。

## Schema 优先于手写类型守卫

在为外部数据逐属性手写类型守卫之前，先检查仓库已有的运行时 Schema 库和现成 Schema。让单一 Schema 负责校验，并从中派生 TypeScript 类型。不要同时维护容易产生偏差的 Schema、重复接口和手写守卫。

```ts
import { z } from "zod";

const UserSchema = z.object({
  id: z.string().uuid(),
  role: z.enum(["admin", "member"]),
});

type User = z.infer<typeof UserSchema>;

function parseUser(input: unknown): User {
  return UserSchema.parse(input);
}
```

若校验失败属于预期分支，使用 `safeParse`。若仓库采用其他 Schema 库，使用其对应的类型推断工具。不要为了写一个守卫而引入新的 Schema 依赖；本规则优先沿用代码库既有的可信 Schema 体系。

## 禁止使用 `as` 类型断言

每一次 `as` 都是一处潜在的运行时崩溃点。仅在类型系统已经验证过断言成立后才做转换。

```ts
import { z } from "zod";

// Don't
const user = data as User;

// Don't
function isUser(data: unknown): data is User {
  return typeof data === "object" && data !== null && "id" in data;
}

// Do
const userSchema = z.object({ id: z.string(), name: z.string() });
type User = z.infer<typeof userSchema>;

function parseUser(data: unknown): User {
  return userSchema.parse(data);
}
```

当类型定义在先时，用该类型注解校验器，这样编译器会拒绝校验范围小于目标类型的校验器。如下例中若删掉对象里的 `name`，赋值就会编译失败。

```ts
type User = { id: string; name: string };

const userSchema: z.ZodType<User> = z.object({ id: z.string(), name: z.string() });
```

在现有代码中重构消除 `as` 时，先定位 TypeScript 无法推断的原因：

- 缺少判别字段：补充判别字段，改用可辨识联合类型。
- 源类型过宽（如 `Record<string, unknown>`）：对其进行收窄。
- 无类型边界：使用定义该结构的 Schema 进行解析；仅在尚无 Schema 时新增。
- 确实无法在类型系统中表达：使用品牌类型或 `satisfies`。

## 类型收窄层级

按推荐优先级从高到低排列：

1. **基于可辨识联合的 `switch` / `if`。** 编译器自动完成收窄。
2. **`in` 运算符。** `"key" in obj` 会收窄到包含该键的变体。
3. **`typeof` / `instanceof`。** 适用于原始类型和类实例。
4. **自定义类型守卫。** 当上述手段不足时使用。
5. **`as` 类型断言。** 仅在完成校验之后使用。

```ts
function area(s: Shape): number {
  if ("radius" in s) return Math.PI * s.radius ** 2; // narrowed to circle
  return s.width * s.height; // narrowed to rect
}
```

## 类型守卫

类型守卫必须真正校验其所声称的条件。撒谎的守卫比 `as` 更危险。

```ts
function isCircle(s: Shape): s is Shape & { kind: "circle" } {
  return s.kind === "circle";
}
```

能用判别字段收窄时，优先使用判别字段收窄。

## 穷尽性检查

在 `default` 分支中，将判别对象赋值给 `never` 类型的局部变量。

```ts
// Value-returning switch
function area(s: Shape): number {
  switch (s.kind) {
    case "circle":
      return Math.PI * s.radius ** 2;
    case "rect":
      return s.width * s.height;
    default: {
      const _exhaustive: never = s;
      return _exhaustive;
    }
  }
}

// Void switch
function handle(s: Shape): void {
  switch (s.kind) {
    case "circle":
      drawCircle(s);
      break;
    case "rect":
      drawRect(s);
      break;
    default: {
      const _exhaustive: never = s;
      void _exhaustive;
    }
  }
}
```

有返回值的 `switch` 采用 return 风格，语句型 `switch` 采用 void 风格。

## 优先使用 `satisfies` 而非 `as`

`satisfies` 在校验类型的同时不会拓宽字面量类型。

```ts
// Don't. Widens, loses literal types.
const config = { theme: "dark", cols: 3 } as Config;

// Do. Validates AND preserves literal types.
const config = { theme: "dark", cols: 3 } satisfies Config;
// config.theme is "dark" (literal), not string
```

## 边界校验

在数据进入系统的边界处校验一次，内部代码直接信任类型。参见 **boundary-discipline** 原则技能。

- **传输格式**（proto、JSON-RPC）：解析时启用 `ignoreUnknownFields`，防止前向兼容变更破坏旧客户端。
- **持久化 JSON：** 使用带版本号的数据块，并在解析外层包裹 `try/catch`。
- **不要在调用链深处重复校验**。

## 从 Schema 派生类型

当 `.proto`、OpenAPI 规范、GraphQL Schema 或数据库迁移文件已经定义了数据结构时，直接从生成类型中派生，不要重复手写。

```ts
// Don't. Duplicate shape, drifts when the schema changes.
type CheckSummary = {
  totalCount: number;
  checks: { name: string; status: string }[];
};
function renderChecks(s: CheckSummary) {
  /* ... */
}

// Do. Derive from the generated schema type.
import type { ChecksMessage } from "<generated module>";
function renderChecks(s: Pick<ChecksMessage, "totalCount" | "checks">) {
  /* ... */
}
```

在编写新接口之前，优先考虑 `Pick`、`Omit`、`Parameters`、`ReturnType`、`Awaited` 和 `typeof`。

## 对象参数

```ts
// Don't. Swap two args, still compiles.
openFile(uri, {
  startLineNumber: 10,
  startColumn: 1,
  endLineNumber: 10,
  endColumn: 1,
});

// Do. Order-independent, self-documenting.
openFile({
  uri,
  selection: {
    startLineNumber: 10,
    startColumn: 1,
    endLineNumber: 10,
    endColumn: 1,
  },
});
```

热路径上可跳过此规则：如逐帧渲染、分词器、解析器，以及任何对对象分配开销敏感的紧凑循环。