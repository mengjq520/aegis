# 创建笔记

创建笔记功能支持用户通过浏览器或 CLI 保存带标题的笔记、取消未完成的草稿，并在另一个面向用户的视图中确认已保存的笔记。

## 子功能

- `create-open`：从各个浏览器入口打开空白编辑器。
- `create-save`：持久化保存标题和正文。
- `create-cancel`：丢弃浏览器中未完成的草稿。
- `create-cli`：通过终端创建相同结构的笔记。

## 操作入口（用户视角）

- 点击浏览器工具栏中的 `New note` 按钮。
- 当焦点不在可编辑字段内时，在浏览器中按 `n` 键。
- 在终端运行 `notes create --title <title> --body <body>`。

## 使用 control-notes 驱动

前置条件：

- Notes 服务在 `http://127.0.0.1:4173` 正常运行。
- 不存在标题为 `Release checklist` 的笔记。
- `control-notes doctor` 输出预期的 URL 和临时数据目录。

- **打开编辑器**：选择 `New note`。运行 `control-notes browser click --role button --name "New note"`。随后出现名为 `Note editor` 的表单，焦点位于 `Title` 文本框。
- **输入内容**：填写标题和正文。运行 `control-notes browser fill --role textbox --name "Title" --value "Release checklist"` 和 `control-notes browser fill --role textbox --name "Body" --value "Tag and publish"`。此时 `Save note` 按钮变为可用状态。
- **保存笔记**：选择 `Save note`。运行 `control-notes browser click --role button --name "Save note"`。界面出现名为 `Note saved` 的状态提示，且标题显示为 `Release checklist`。
- **确认持久化**：返回笔记列表并重新打开该笔记。运行 `control-notes browser click --role link --name "All notes"` 和 `control-notes browser click --role link --name "Release checklist"`。编辑器中均显示已保存的标题和正文内容。
- **取消草稿**：新建笔记，输入 `Discard me`，然后选择 `Cancel`。依次运行 `control-notes browser click --role button --name "New note"`、`control-notes browser fill --role textbox --name "Title" --value "Discard me"` 和 `control-notes browser click --role button --name "Cancel"`。页面返回笔记列表，且列表中不存在 `Discard me` 链接。
- **CLI 入口**：创建第二条笔记。运行 `control-notes cli -- notes create --title "CLI note" --body "Created from terminal" --format json`。退出码为 `0`，且标准输出包含新笔记的 ID 和标题。
- **留存凭证**：从 `All notes` 重新打开两条已保存的笔记。运行 `control-notes browser snapshot --aria --path artifacts/create-note/list.aria.txt` 和 `control-notes browser screenshot --path artifacts/create-note/list.png`。产物中显示 `Release checklist` 和 `CLI note`。

## 注意事项

- 当文本框处于焦点状态时，按 `n` 会直接输入该字符，而不会打开新编辑器。
- 标题在保存时会去除首尾空白（trim）。断言时应校验渲染后的标题，而非草稿输入框中的原始值。
- 仅凭保存状态提示不足以作为持久化凭证，必须从列表中重新打开笔记进行确认。
- 在测试数据（fixture）清理阶段移除 `Release checklist` 和 `CLI note`，但保留对应的凭证产物。