# UI Design Skill · 从排列到交互

这个 Codex Skill 把界面规范落实到控件行为和布局。设计时先确定用户要做的事、内容的阅读顺序与操作位置，再定义控件形状和各状态，最后用真实页面验证。

[设计规则与官方出处](.agents/skills/ui-design/DESIGN.md) · [Skill](.agents/skills/ui-design/SKILL.md) · [设计令牌](.agents/skills/ui-design/tokens.css) · [示例源码](example/)

## 示例 · 一刻专注时钟

|准备专注|切换任务、选 15 分钟并开始|
|---|---|
|![准备](docs/desktop.png)|![运行](docs/desktop-running.png)|

- **M3 Expressive 形状**。点击花瓣形时钟，轮廓变成圆角方形，播放图标变为暂停。文字和命中框保持稳定。开启减少动效后直接切换。这是原生 Web 自绘示例。
- **连接式按钮组**。时长互斥。按住选项只改变该项轮廓，松手后选中项变成带勾的胶囊。运行或暂停时锁定时长和任务，重置后解锁。
- **Apple HIG 排列**。主任务在前，参考清单在后。行首图标、正文和尾部勾号各自对齐，行间分隔线从文字起点开始。整行可选，使用说明按需展开。
- **响应式布局**。平板和桌面并排显示计时与任务，手机将任务移到下方。跨断点保留当前任务和计时状态。间距与列网格参考 Fluent 2 和 Carbon。

[平板准备](docs/tablet.png) · [平板运行](docs/tablet-running.png) · [手机准备](docs/mobile.png) · [手机运行](docs/mobile-running.png)

在仓库根目录执行 `python -m http.server 3000 --bind 127.0.0.1`，打开 [本地示例](http://127.0.0.1:3000/example/)。示例使用内置任务，刷新后恢复初始状态。

## 调用 Skill

项目级技能位于 `.agents/skills/ui-design/`。迁移时复制整个目录，把 AGENTS.md 中的流程合并到目标项目，并按真实用户和技术栈完善项目 DESIGN.md。根目录的 DESIGN.md 和 SKILL.md 是符号链接，不支持链接时直接读取技能目录内的文件。

示例指令

> $ui-design 为专注时钟增加一组休息时长。先读规范，说明选项与开始按钮的区别，画出任务行的对齐关系。按住时相邻选项不要移动。检查小屏长标题、键盘焦点和减少动效，截图并修复后复测。

## 验证

在 Python 3.10+ 环境运行以下命令。优先使用系统 chromium，也可安装 Playwright 的浏览器。

```sh
python -m pip install playwright
python -m playwright install chromium
python .agents/skills/ui-design/check.py
```

内置测试自动启动临时服务。在 320、390、639、640、768、1023、1024、1440 CSS px 测量窗格位置、列表列线和分隔线、点击区以及按压前后的位置。实际操作选任务、选时长、计时、暂停、重置和展开说明，并检查跨断点状态、减少动效和放大字号。[检查记录](docs/report.json) 中空数组表示未检出错误。

其他项目可传入页面地址和就绪选择器。

```sh
python .agents/skills/ui-design/check.py http://127.0.0.1:3000/example/ --ready '#timer' --out review/clock
```

传入 URL 时执行通用几何、加载和控制台检查，项目特有的操作需要补充用例。脚本输出截图与 JSON，失败时退出码非零。Codex 按 Skill 逐张审图，修复源码后重跑。脚本自身不会改写业务代码。
