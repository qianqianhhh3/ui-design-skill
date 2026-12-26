# UI Design Skill

用 Codex 把页面设计、开发、浏览器截图、视觉审查和修复复测串起来。仓库自带一个可运行的原生 Web 示例 **Prism 色彩令牌目录**。

[技能指令](.agents/skills/ui-design/SKILL.md) · [设计规范与四套官方资料对照](.agents/skills/ui-design/DESIGN.md) · [CSS 令牌](.agents/skills/ui-design/tokens.css) · [示例源码](example/)

![Prism 色彩令牌目录桌面截图](docs/desktop.png)

## 在 Codex 中使用

在仓库中打开 Codex，项目级技能位于 `.agents/skills/ui-design/`。根目录 AGENTS.md 规定每次页面变更都要读取规范并进行三端审查。迁移时复制整个技能目录，把 AGENTS.md 中的流程合并到目标项目，并按实际产品更新项目 DESIGN.md。根目录的 DESIGN.md 和 SKILL.md 是链接，若系统不支持符号链接，请直接读取技能目录中的文件。

可以在本仓库输入以下示例指令。

> $ui-design 请给 example/index.html 增加按品牌色、状态色和中性色筛选的功能。筛选与搜索可叠加，提供清空按钮。先读取设计规范并保存基线，再开发。实际测试键盘操作和无结果状态，检查三端截图，修复发现的问题并复测。

## 运行现有示例

在仓库根目录运行以下命令，然后打开 [本地示例](http://127.0.0.1:3000/example/)。搜索「品牌主色」或 `#3455db`，点击卡片复制 `var(--brand)`。右上角可下载完整令牌样式表。

```sh
python -m http.server 3000 --bind 127.0.0.1
```

## 自动检查和人工审图

需要 Python 3.10+。检查器优先使用系统 chromium，否则使用 Playwright 安装的浏览器。

```sh
python -m pip install playwright
python -m playwright install chromium
python .agents/skills/ui-design/check.py
```

默认自动启动临时本地服务，检查示例的列数、卡片重叠、命中区、溢出、键盘焦点、空态、搜索、剪贴板与下载内容。检查其他运行中的页面时可用以下命令。

```sh
python .agents/skills/ui-design/check.py http://127.0.0.1:3000/example/ --ready '.sample' --out review/colors
```

传入 URL 时只做通用几何、加载和错误检查，业务交互需要另加用例。失败时退出码非零。查看输出目录中的 report.json 和三张 PNG。脚本负责检测，Codex 按 Skill 读图、改源码和重跑。此流程需要在使用技能的会话中执行。

## 实测记录

Chromium 视口宽度为 320、390、639、640、768、1023、1024、1440 CSS px。[自动检查结果](docs/report.json) 中空数组表示该宽度未检出错误。

首轮平板截图中，每组四张色卡的最后一张单独占一行。将平板栅格从 6 列调为 8 列，每卡仍跨 2 列，并补齐图标、描边与分区色。复测后平板每行四张，手机每行两张。

[平板修复前](docs/tablet-before.png) · [平板修复后](docs/tablet.png) · [手机](docs/mobile.png) · [桌面](docs/desktop.png)
