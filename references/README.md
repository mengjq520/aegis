# References

第三方参考资源。**不入父仓 git 历史**（见 `.gitignore`）。

## 用途

- 完整第三方工具仓 / 学习参考
- 与 `agents/` `skills/` `rules/` 等 Aegis 资产**严格区分**
- **不参与** Aegis Schema 校验

## Workflow 蓝图

Workflow YAML 唯一源在项目根 **`workflows/`**，运行 `bin/aegis sync` 生成 Slash 命令。

## gstack/

- **来源**：https://github.com/garrytan/gstack.git
- **版本（pinned）**：`1868636f49020a3092c44d3cbfed2c0eb8fcddc4`
- **用途**：设计 / QA / review 等参考 skill 集合
- **状态**：本地副本 + `.gitignore`（网络通后可转 submodule）

## 添加新参考

1. 须为完整独立项目（含 LICENSE）
2. 加入 `.gitignore`
3. 在本文件登记来源、版本、用途
