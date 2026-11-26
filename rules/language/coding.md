---
description: Java 源码、命名、类名、方法名、OOP、异常、集合、线程
alwaysApply: false
paths: **/*.java
---

# Java 编码约束

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 恒生Java编码规范.md

## 命名

- 1.1 【强制】不能以下划线/美元符号开始或结束。严禁拼音与英文混合。
- 1.2 【强制】类名 UpperCamelCase（如 `UserService`）；方法名/参数/变量 lowerCamelCase。
- 1.3 【强制】常量全大写+下划线（如 `MAX_COUNT`）。包名全小写+自然语义英文。
- 1.4 【强制】POJO 布尔变量禁用 `isXxx`；数组声明用 `int[]` 格式。
- 1.6 【强制】Service/DAO 暴露接口，实现类 `Impl` 后缀。

## 常量与数值

- 2.1 【强制】禁止魔法值，定义有意义的命名常量。
- 2.2 【强制】long 赋值用大写 L（如 `100L`，不用 `100l`）。
- 2.5 【强制】浮点数用 BigDecimal，禁止 `new BigDecimal(double)` 构造函数。
- 2.6 【强制】`equals` 用常量或有值对象调用。包装类与 String 禁止用 `==`。

## 代码格式

- 3.1 【强制】4 空格缩进，禁止 Tab。文件编码 UTF-8，换行 Unix 格式。
- 3.2 【强制】一行不超 120 字符。一行不能有多条语句。
- 3.3 【强制】大括号：左前不换行、左后换行、右独占一行（K&R 风格）。
- 3.5 【强制】单方法不超 100 行。Dot(.) 前不允许空格，可换行。

## OOP

- 4.1 【强制】静态方法通过类名调用，不用对象引用。覆写加 `@Override`。过时方法加 `@Deprecated`。
- 4.2 【强制】POJO 属性用包装类型；RPC 参数和返回值用包装类型。
- 4.3 【强制】POJO 必须有 `toString()`。禁止 `isXxx()` 与 `getXxx()` 并存。
- 4.4 【强制】构造方法禁业务逻辑。循环内字符串拼接用 `StringBuilder`。
- 4.5 【强制】禁止使用 `System.out`/`System.err`、`java.sql.Date`、裸类型强转。
- 4.6 【强制】禁止 import 重复或无用的包。禁止对方法入参重新赋值。
- 4.8 【强制】枚举类属性只读。

## 集合

- 5.1 【强制】重写 `equals` 必须重写 `hashCode`。Set 存储和 Map 键对象须重写二者。
- 5.2 【强制】`subList` 不可强转；对原集合增删会抛异常。
- 5.3 【强制】集合转数组用 `toArray(T[])`；`Arrays.asList()` 不可 add/remove。
- 5.4 【强制】不在 foreach 中 remove/add。`Comparator` 须满足自反/传递/对称性。
- 5.5 【强制】Dubbo/Hessian 会擦除 RPC **方法参数** `List<Long>` 的元素泛型，小整数反序列化后是 `Integer`。提供者端禁止直接对元素做 Long 拆箱（`id > 0`、算术、`Long.valueOf`、`contains(Long)`），必须先按 `Number` 归一化：

  ```java
  for (Object value : sourceIds) {
      if (value instanceof Number) {
          long id = ((Number) value).longValue();
          if (id > 0) {
              // 使用 id
          }
      }
  }
  ```

  禁止 `sourceIds.stream().filter(id -> id > 0)`、`for (Long id : sourceIds)`：编译器会在 lambda/循环入口插入 `checkcast Long`，元素是 Integer 时抛 `Integer cannot be cast to java.lang.Long`（被 jrescloud 包装成 `BaseBizException(-1)`，外层日志只剩“XX-HTTP触发失败”）；`contains(Long)` 则会静默返回 false。DTO 字段中的 `List<Long>` 泛型可保留、不受影响，风险只在方法参数。参考实现：`FundConfirmDateServiceImpl#doListStaleConfirmFunds`。已发生两次：T202606042296-1、T202610213467。

## 并发

- 6.1 【强制】线程池通过 `ThreadPoolExecutor` 创建，禁止 `Executors`。线程须命名。
- 6.2 【强制】`SimpleDateFormat` 禁止 static。高并发禁止用方法级锁包住无竞争代码。
- 6.3 【强制】多资源同时加锁须顺序一致防死锁。并发改同一记录须加锁。
- 6.4 【强制】`Timer` 单任务异常会终止全部任务，用 `ScheduledExecutorService`。
- 6.6 【强制】`HashMap` 高并发 resize 可能死链，用 `ConcurrentHashMap`。

## 控制语句

- 7.1 【强制】switch 必须有 default，每个 case 必须终止或注释继续位置。
- 7.2 【强制】if/else/for/while/do 必须用大括号。禁止超 3 层嵌套（if/for/try）。
- 7.3 【强制】高并发场景不用"等于"做中断条件。

## 注释

- 8.1 【强制】类/属性/方法/枚举字段必须 Javadoc 注释（`/** */`），含创建者和日期。
- 8.2 【强制】抽象方法必须 Javadoc 并说明功能。

## 异常

- 9.1 【强制】可预检查的 RuntimeException 不用 catch 处理。异常不用于流程控制。
- 9.2 【强制】捕获必须处理，最外层须转化。事务代码 catch 后须手动回滚。
- 9.3 【强制】finally 关闭资源/流，其内部也 try-catch。finally 不用 return。
- 9.4 【强制】捕获异常须与抛异常匹配或为其父类。

## 日志

- 10.2 【强制】异常信息含案发现场+堆栈。trace/debug/info 须条件输出或占位符。
- 10.4 【强制】国际化部署须全英文日志。

## 依赖

- 11.1 【强制】版本号：主.次.修订，起始 1.0.0。线上不依赖 SNAPSHOT。
- 11.2 【强制】统一版本变量管理。禁止同 GroupId/ArtifactId 不同 Version。
- 11.4 【强制】日期格式禁用大写 `YYYY`，用 `yyyy`。时间获取用 `System.currentTimeMillis()`。
