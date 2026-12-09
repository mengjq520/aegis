---
name: graph-query
description: >-
  Query existing Graphify code and knowledge graphs on demand for architecture,
  symbols, relationships, call paths, dependencies, debugging, change impact and
  related documents. 不要求 MCP；按需检索，不自动建图。
---

# 图谱检索

Agent 自主判断图谱是否能减少搜索范围或补充证据。简单修改、已知文件或直接源码搜索更合适时，跳过图谱。业务规则与设计文档需要权威来源时，使用 svn-query。

## 查询现有图谱

1. 确认当前目标仓库和扫描根目录。只使用该仓库的 graphify-out/graph.json；如有经过来源及版本验证的团队共享压缩图谱，也可只读读取其内容，不修改制品。
2. 检查图谱存在、非空、可解析；记录可获得的来源、版本与新鲜度。无法证明索引新鲜时标记为未知。
3. 按问题选择已安装的 Graphify CLI：
   - `graphify query "关键词"`：节点和邻域，默认 BFS。
   - `graphify query "关键词" --dfs`：沿关系深度探索。
   - `graphify path "节点A" "节点B"`：路径。
   - `graphify explain "节点"`：节点及连接。
4. 查询词应基于真实节点标签，必要时从图谱词汇选择中英文对应词。命令在目标仓库根目录执行，参数作为独立参数传递。
5. CLI 不可用、失败或共享图谱尚未展开时，用已有 Python 解释器及标准库 json、gzip、collections 直接读取已核实的图谱。检查 nodes 与 links（或 edges）的实际结构；按节点 id 建索引，按 source/target 建邻接表。保留关系类型、方向、置信度、来源位置及平行边。按需执行 BFS/DFS 或最短路径；调用方查询走入边，被调用方走出边。无向图或方向未证实不得声称调用方向已确定。限制深度、结果数量与输出预算。无需安装额外包。Windows CMD/PowerShell 使用 python 或 py -3，macOS 使用 python3；不要使用 Bash 专属命令替代原生终端操作。
6. 图谱缺失、无命中、过期或无法读取时，继续使用宿主源码搜索、文件读取、配置、测试、Git 历史或 svn-query；标明没有取得有效图谱证据。不要为普通查询自动安装、构建、更新、启动服务或 watch。

## 证据与边界

- 图谱仅提供导航线索；验证关键关系与当前源码、配置、测试或运行事实。
- 区分已提取、推断、歧义和未知关系；Graphify 的影响范围不是专用静态分析器的等价替代。
- 对图谱数据只读。不要自动回写答案、生成缓存、修改图谱或启用额外服务。
- 用户明确要求建图、更新或导出时才交给 graphify Skill。
- 输出相关节点、关系、文件位置、验证证据和数据限制；不要声称未执行的检索已经成功。
