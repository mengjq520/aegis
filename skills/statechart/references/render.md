# 渲染图表

使用 npm 包 `pele@1.9.0` 渲染你展示的每个 `.mmd` 文件，并将生成的 SVG 提供给用户。在仓库外部一次性安装 Pele。将每个 SVG 文件写在对应 `.mmd` 文件的同级目录下，保持同名。API 文档见 https://pele.run/api。调用 `render` 时传入选项 `{ limit: 1_000_000, outputLimit: 8_000_000, maxEdges: 10_000 }`，因为 Pele 的默认限制可能无法容纳包含 500 个状态的图表。当 Pele 抛出 `PeleError` 时，向用户展示 Mermaid 文本内容和错误信息。

## 配色

Pele 会忽略 Mermaid 的 `theme` 和 `themeVariables`。请在 `.pele` 上设置其 `--pele-*` CSS 变量，完整变量列表见 https://pele.run/theming。命令会为每个状态分配所属分组的颜色类（例如 `class sN teal`），用 `class sN breaks` 或 `class sN mayBreak` 标记存在缺陷的状态，用 `class sN bugPath` 标记通往缺陷最短路径上的每个状态，并用 `class sN repeats` 标记 `PROPERTY` 反例中无限循环的状态。Pele 会将这些类名添加到对应的状态节点上，通过 CSS 为这些类着色。

为确保任意 Mermaid 查看器都能显示缺陷标记，`.mmd` 文件中包含针对 `breaks` 和 `mayBreak` 的 `classDef` 行，但不包含分组颜色、`bugPath` 或 `repeats` 的 `classDef`。Pele 会将每个 `classDef` 定义的颜色写入节点的 `style` 属性，而 `style` 属性的优先级高于常规 CSS 规则，因此下文中的标记规则均使用了 `!important`；若不加 `!important`，深色主题下仍会保留浅色标记的配色。缺陷标记控制填充色与文字颜色，`bugPath` 和 `repeats` 控制边框样式。请将标记规则置于分组颜色规则之后，以保证标记覆盖分组颜色。

以下配色为建议值（沿用自旧版技能的配色方案）。将它们放入每个 SVG 开头的 `<style>` 元素中，SVG 即可自动跟随查看器的浅色或深色模式设置。

```css
.pele {
  --pele-bg: #ffffff;
  --pele-fg: #1c1c1c;
  --pele-muted: #656565;
  --pele-line: #808080;
  --pele-surface: #fcfcfc;
  --pele-surface-alt: #f1f1f1;
  --pele-border: #c9c9c9;
}
.pele .blue rect { fill: #c3e0ff; }
.pele .orange rect { fill: #f0d3bf; }
.pele .purple rect { fill: #e3d5ff; }
.pele .yellow rect { fill: #f0dcbf; }
.pele .teal rect { fill: #bfe3df; }
.pele .tan rect { fill: #e5d9ce; }
.pele .pink rect { fill: #ffcbe6; }
.pele .breaks rect {
  fill: #ffecee !important;
  stroke: #e72e3b !important;
  stroke-width: 2.5px !important;
}
.pele .breaks text {
  fill: #cd2834 !important;
}
.pele .mayBreak rect {
  fill: #fff3e6 !important;
  stroke: #e8730c !important;
  stroke-width: 2.5px !important;
}
.pele .mayBreak text {
  fill: #b85a06 !important;
}
.pele .bugPath rect {
  stroke: #1680f3 !important;
  stroke-width: 2.5px !important;
}
.pele .repeats rect {
  stroke: #9b35d6 !important;
  stroke-width: 2.5px !important;
  stroke-dasharray: 6 3;
}
@media (prefers-color-scheme: dark) {
  .pele {
    --pele-bg: #1f1f1f;
    --pele-fg: #f5f5f5;
    --pele-muted: #acacac;
    --pele-line: #939393;
    --pele-surface: #121212;
    --pele-surface-alt: #2c2c2c;
    --pele-border: #4e4e4e;
  }
  .pele .blue rect { fill: #1b3857; }
  .pele .orange rect { fill: #573117; }
  .pele .purple rect { fill: #3c2e57; }
  .pele .yellow rect { fill: #573d17; }
  .pele .teal rect { fill: #174641; }
  .pele .tan rect { fill: #3d3127; }
  .pele .pink rect { fill: #57233e; }
  .pele .breaks rect {
    fill: #2e2021 !important;
    stroke: #cf2b35 !important;
  }
  .pele .breaks text {
    fill: #ff6463 !important;
  }
  .pele .mayBreak rect {
    fill: #2e2619 !important;
    stroke: #d0700f !important;
  }
  .pele .mayBreak text {
    fill: #ffa257 !important;
  }
  .pele .bugPath rect {
    stroke: #116dd2 !important;
  }
  .pele .repeats rect {
    stroke: #9a3fcf !important;
  }
}
```