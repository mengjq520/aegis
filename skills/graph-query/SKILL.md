---
name: graph-query
description: >-
  Query existing Graphify code and knowledge graphs on demand for architecture,
  symbols, relationships, call paths, dependencies, debugging, change impact and
  related documents. 不要求 MCP；按需检索，不自动建图。
---

# 图谱检索

Agent 自主判断图谱是否能缩小搜索范围。简单任务直接搜索源码；业务规则与设计文档使用 svn-query 查证。

## 执行

1. 确认目标仓库及图谱实际扫描根目录。多仓工作区按所需子仓及覆盖它的工作区图谱发现，不将当前目录等同于扫描根目录。查实际存在的图谱制品：
   - 运行图谱：`graphify-out/graph.json`。
   - 团队共享图谱：`graphify/graph.json.gz` 或 `.claude/graphify/graph.json.gz`，核对相应 `team-manifest.json`、扫描范围和版本。
   - 仅项目明确声明的旧路径（如 `.claude/graphify/graph.json`）才作为兼容候选。
   缓存目录或报告存在不等于图谱可用。选定实际可读制品后显式传入绝对 `--graph` 路径；无适用制品则按下文降级。
2. 优先使用本 Skill 同目录的 `query.py`，不要求 Graphify CLI 已安装。命令在目标仓库根目录执行；将 QUERY_SCRIPT 替换为实际 Skill 目录内 query.py 的绝对路径。使用参数传递而非拼接可执行代码。

Windows CMD / PowerShell：
```text
python "QUERY_SCRIPT" search "关键词"
python "QUERY_SCRIPT" bfs "节点ID" --depth 2
python "QUERY_SCRIPT" dfs "节点ID" --depth 4
python "QUERY_SCRIPT" path "节点A" "节点B"
python "QUERY_SCRIPT" bfs "节点ID" --direction in --relation calls
python "QUERY_SCRIPT" search "关键词" --graph "<实际图谱绝对路径>"
```

Windows 若 python 不可用，试已安装的 `py -3`；macOS 使用 `python3` 替代 python。无需 Bash、额外包或服务。

3. search 匹配节点标签、ID、来源路径及标签词。先用真实命中结果确定节点 ID；必要时根据图谱词汇扩展中英文关键词，禁止虚构节点。bfs/dfs 查询邻域；path 查询指定方向和范围内的最短路径；节点解释用 bfs --depth 1。
4. 按需设置 --depth（0–20）、--limit（1–1000，默认50）、--edge-limit（1–5000，默认100）；可重复 --relation 精确筛选真实边类型。方向仅对明确 directed=true 的图有效，in/out 不等于 calls，需核对边类型和源码。结果为有界子图，不能证明全局不存在关系。
5. 若脚本不可用且已有 Graphify CLI，可按需用 graphify query/path/explain 查询同一已核实的本地图谱；不自动安装。退出码0表示有结果，1表示范围内无命中，2表示错误；图谱缺失、过期、不可读、无命中或执行失败时，继续源码搜索、文件读取、配置、测试、Git 历史或 svn-query。不得因检索失败阻断普通任务。

## 证据与边界

- 图谱只作导航线索；以当前源码、配置、测试、运行事实和权威业务文档核实关键关系。
- 脚本不判定索引新鲜度；结合实际版本、工作区变更和制品来源判断。非目标版本或来源不明图谱至多用于导航，不将其关系当成目标版本事实，关键位置按目标提交复核。
- 保留节点、边、置信度、来源位置；区分已提取、推断、歧义和未知关系。影响分析并非完整静态分析。
- 只读检索；不自动安装、构建、更新、回写答案、生成缓存或启动服务。用户明确要求建图、更新或导出时交给 graphify Skill。
- 输出实际查询方式、相关关系、文件位置、核实证据和限制，不声称未执行的检索已经成功。

## 边界

- 图谱只作导航线索，不是事实依据。与当前源码、配置、测试不一致时，以源码为准并说明差异。
- 回复里区分图谱未发现、存在但不可用、查询无命中、实际命中；记录实际制品位置及用源码核实的关系。
