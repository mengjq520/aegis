# 搜索笔记

搜索功能支持用户按标题或正文检索笔记、查看匹配项，并区分无匹配结果与搜索不可用状态。

## 子功能

- `search-open`：从各个受支持的浏览器入口打开搜索。
- `search-match`：在不修改笔记数据的前提下返回标题和正文匹配项。
- `search-open-result`：在笔记编辑器中打开搜索结果。
- `search-empty`：当查询无匹配结果时显示完整的空状态。
- `search-clear`：清除查询内容并恢复最近笔记视图。
- `search-cli`：在终端中返回相同的匹配笔记。

## 使用入口（用户视角）

- 点击浏览器工具栏中的 `Search` 按钮。
- 当浏览器焦点不在可编辑字段内时，按下 `/`。
- 在终端中运行 `notes search <query>`。

## 通过 control-notes 驱动

前置条件：

- Notes 服务在 `http://127.0.0.1:4173` 运行正常。
- 临时数据目录中包含标题为 `Quarterly plan`、正文为 `Draft budget` 的笔记。
- `control-notes doctor` 返回预期的 URL 和数据目录。

- **工具栏入口。** 点击 `Search` 按钮。运行 `control-notes browser click --role button --name "Search"`。此时应弹出名为 `Search notes` 的对话框，且焦点位于其搜索框内。
- **键盘入口。** 关闭对话框，将焦点置于页面上，然后按 `/`。运行 `control-notes browser press --key "/"`。此时应弹出同一对话框，且页面中不会输入斜杠字符。
- **标题匹配。** 输入 `quarterly`。运行 `control-notes browser fill --role searchbox --name "Search notes" --value "quarterly"`。`Search results` 列表中应包含 `Quarterly plan`，且不包含 `Grocery list`。
- **正文匹配。** 将查询词替换为 `budget`。运行 `control-notes browser fill --role searchbox --name "Search notes" --value "budget"`。结果项 `Quarterly plan` 仍保持可见，并附带正文匹配摘录。
- **打开结果。** 选择 `Quarterly plan`。运行 `control-notes browser click --role link --name "Quarterly plan"`。对话框关闭，编辑器标题显示为 `Quarterly plan`。
- **空状态。** 重新打开搜索并输入 `volcano`。运行 `control-notes browser fill --role searchbox --name "Search notes" --value "volcano"`。搜索完成后，应出现名为 `No matching notes` 的状态提示。
- **清除查询。** 选择 `Clear search`。运行 `control-notes browser click --role button --name "Clear search"`。搜索框变为空，且 `Recent notes` 区域替换原结果列表。
- **CLI 匹配。** 在终端中执行搜索。运行 `control-notes cli -- notes search "quarterly" --format json`。退出码为 `0`，且标准输出包含一个标题为 `Quarterly plan` 的对象。
- **CLI 未命中。** 搜索不存在的值。运行 `control-notes cli -- notes search "volcano" --format json`。退出码为 `0`，且标准输出为 `[]`。
- **存证。** 捕获已填充结果的状态。运行 `control-notes browser snapshot --aria --path artifacts/search/results.aria.txt` 和 `control-notes browser screenshot --path artifacts/search/results.png`。两份产物均能识别 Notes、查询词以及 `Quarterly plan`。

## 注意事项

- 当编辑器或搜索框持有焦点时按 `/`，会直接输入字符而非打开搜索。
- 搜索结果会在短暂防抖（debounce）后更新。请等待结果列表或空状态出现，切勿使用固定时长休眠。
- 已归档笔记默认被排除，除非用户启用 `Include archived`。
- CLI 默认输出人类可读格式。编写稳定断言时请使用 `--format json`。
- 打开搜索结果会改变浏览器状态。在验证下一条查询前需重新打开搜索。