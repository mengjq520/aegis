# 设计文档路径

运行 `scripts/design_output_path.py`，不要手写目录名。

```bash
python3 "<skill>/scripts/design_output_path.py" \
  --project-dir "<项目根>" \
  --task-no "<T…>" \
  --design-type "<架构设计|概要设计|详细设计>" \
  --requirement-title "<真实需求标题>"
```

`--task-no`、`--design-type`、`--requirement-title` 用 preflight JSON 的 `task_no`、`type_name`、`task_title`。退出码 `0` 且 `ok=true` 时用返回的 `main_doc`、`word_doc`、`diagrams_dir`。

```text
design/{任务编号}-{需求名称}-{设计类型}/
├── {需求名称}-{设计类型}.md
├── {需求名称}-{设计类型}.docx
└── diagrams/
```

需求名称不缩写；一任务一目录；修订改原文件，不加时间戳副本。图表进 `diagrams/`，正文用相对路径引用。新建目录可加 `--apply`；检查引用可加 `--check-refs`。
