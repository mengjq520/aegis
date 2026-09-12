# wiki-maintain 测评

见 [`../README.md`](../README.md) 标准布局。

| 目录       | 用途                                                    |
| ---------- | ------------------------------------------------------- |
| `offline/` | compile pattern 离线路 exam（skill-evolve 任务考卷）    |
| `pilot/`   | 框架域 evolution 夹具（skill-refs 提取 + sandbox wiki） |

```bash
# pilot 闭环 smoke（维护者）
python3 -m unittest discover -s maintainer/eval/tests -p 'test_wiki_maintain_pilot.py' -v
```

Fixture defaults：`pilot/defaults.json`（`use_fixture=true` 时由 skill-evolve 使用）。
