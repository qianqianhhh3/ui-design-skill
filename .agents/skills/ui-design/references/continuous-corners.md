# 连续圆角的选择与验收

## 设计判断

先识别轮廓的用途，再选半径和曲率。半径决定角有多大，连续性决定直线如何进入弯曲段。普通圆弧和直线相切（G¹），接点曲率从 0 跳到 1/r。G² 还要求两侧有相同的有向曲率。圆角放大、提高阴影或使用更多折线采样都不能保证这一点。

|对象|设计规则|验收重点|
|---|---|---|
|面板、卡片、弹层、图标底板|Apple 风格优先 continuous。用同一个轮廓生成底色、裁剪、描边和投影。|斜光或高对比背景下检查接缝。焦点环应在裁剪层外。|
|分组列表|仅绘制组容器的外角。首尾行背景跟随外轮廓，中间行保持直边。|滚动、选中和按下时边缘不露底。|
|嵌套容器|内半径从 max(外半径 − 内缩距离, 0) 起算，保持视觉同心。|该公式是起点。等距描边使用真实偏移轮廓，在 45° 处复查间距。|
|胶囊、头像、M3E 异形、连接式按钮|保持原有组件语义和状态形状。优先使用平台胶囊或圆，连接处单独定义。|不能给全部组件统一套大圆角。检查按下、选中和变形中间帧。|

## 按技术栈落地

- SwiftUI 用 [RoundedRectangle](https://developer.apple.com/documentation/swiftui/roundedrectangle) 的 `RoundedRectangle(cornerRadius: radius, style: .continuous)`。用同一形状做 fill、clipShape 和 strokeBorder。UIKit 在设置 cornerRadius 后设 `layer.cornerCurve = .continuous`，参考 [CALayer.cornerCurve](https://developer.apple.com/documentation/quartzcore/calayer/cornercurve)。裁剪内容和绘制外阴影分层，避免 masksToBounds 截断阴影。原生 continuous 表示平台外观，不据此声称知道私有控制点。
- 已采用 Mochi Compose 时先查锁定版本。优先 `MochiTheme.shapes`，自定义半径用 `MochiRoundedRectangle(24.dp)`，胶囊用 `MochiTheme.shapes.full`。让 Surface 的 shape、背景、点击反馈共用同一个 Shape。避免新增已弃用的 G2RoundedShape。不要为单个圆角强行引入整套组件库。
- 在其他 Compose 工程先检查现有 Shape 实现。Capsule 上游已建议新项目查看 [Shapes](https://github.com/Kyant0/Shapes)，集成前核实平台和版本。自绘时按尺寸、密度、半径和方向缓存路径，尺寸变化时重算。
- Web 项目可直接复用本技能 assets/continuous-corners.mjs。该模块只处理四角等半径的矩形。把模块和 LICENSE-Capsule.txt 一起带到项目中，按下方例子把路径作用在背景层。圆角值取物理布局前的 CSS px。浏览器不支持路径时保留普通 border-radius 并在报告中标明降级。异形、多半径和任意路径需要另行实现。

```js
import { observeCorners } from './continuous-corners.mjs';
const dispose = observeCorners(document.querySelectorAll('.panel'));
// 在卸载组件时调用 dispose()。动态插入的面板在挂载时注册。
```

```css
.panel { position: relative; isolation: isolate; border-radius: var(--radius); }
.panel::before {
  content: ""; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: var(--surface); border-radius: inherit;
}
.panel[data-g2]::before { border-radius: 0; clip-path: var(--g2-path); }
```

这个示例适用于无边框面板。路径从元素的 border box 计算，若存在边框，需把路径放在相同大小的层上。只修改半径时调用返回函数的 refresh() 方法。要绘制投影，在裁剪层外做 drop-shadow，或用同一路径的 SVG。不能用裁剪掩盖内容溢出。

## 路径与验收

每个角按「直边 → 三次贝塞尔 → 圆弧 → 镜像贝塞尔 → 直边」建立。首三个控制点在直线上，起点曲率为 0。末端方向沿圆弧切线，控制柄长度按圆弧曲率求解。用有向曲率 κ = cross(B′, B″) / |B′|³ 检查接点，并单独检查位置、切向与非零速度。

1. 同尺寸同半径切换 G¹ 和 G²，在浅底、深底和高倍放大下检查肩部过渡。检查主次层级是否保持，禁用、聚焦、按压时轮廓与命中区是否稳定。
2. 测试零半径、常用半径、接近或超过短边一半、横竖长条、正方形及动态变宽变高。空尺寸跳过，半径限于短边一半。监测自交、尖角、溢出和残留旧路径。
3. 对自绘曲线运行几何测试。截图不能证明 G²。原生实现用平台文档和设备状态截图验收。报告使用的平台、路径、降级及未验证项。

## 实现来源

[MochiContinuity](https://github.com/feice11/mochi-compose/blob/c6a7cf01150661fce7cc509a5620325aa07b6a4f/mochi-compose/src/commonMain/kotlin/ui/feice/mochi/shape/MochiContinuity.kt) 将完全平滑的等半径角交给 Capsule 默认实现。[G2Shape](https://github.com/feice11/mochi-compose/blob/c6a7cf01150661fce7cc509a5620325aa07b6a4f/mochi-compose/src/commonMain/kotlin/ui/feice/mochi/shape/G2Shape.kt) 说明了旧接口与替代项。

Web 适配参考 [Capsule G2ContinuityProfile](https://github.com/Kyant0/Capsule/blob/3ceaaae1f9bb3c43872ede38d0b462985377b76d/capsule/src/main/java/com/kyant/capsule/continuities/G2ContinuityProfile.kt) 和 [G2Continuity](https://github.com/Kyant0/Capsule/blob/3ceaaae1f9bb3c43872ede38d0b462985377b76d/capsule/src/main/java/com/kyant/capsule/continuities/G2Continuity.kt)，遵循 Apache-2.0。短边空间紧张时，本模块取统一的圆弧和贝塞尔端点曲率，再按各轴剩余空间限制延伸。此处追求几何连续和相近的外观，不承诺与 Apple 或 Mochi 逐像素相同。
