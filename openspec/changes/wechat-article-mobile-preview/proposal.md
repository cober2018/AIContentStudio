# 审稿页显示公众号长文的手机版式（和推草稿箱是同一份）

## Why
用户 12-05 审知数Talk《震荡市都在看高股息，软件里的股息率为什么不能直接信》（P94 / U163 / Master 749 v3）时，对审稿页的正文显示不满意：审稿看到的不像读者在微信里看到的。流程上要先把带插图的公众号长文定稿，再派生图文和视频，所以审稿时必须看到真实版式。

现状（2026-12-05 核对）：
- 推草稿箱的正文由 `wechat_official_render.build_article_render` 生成：v1/v2 是没有样式的 `<h2>/<p>`，v3 是导入的原文 HTML 原样推。`wechat_html.py` 只给旧的 content_harness 用，不支持图和表。
- `channel_adapters` 的 wechat.article 适配只收「纯段落 + 图片」。稿件里有标题、导读卡（callout）或加粗就报 `source_structure_requires_explicit_mapping`，所以 Master 749 现在推不进草稿箱。
- 知数Talk 已发表的文章是 new_media 用 WeWrite `tech-modern` 主题转成全内联样式 HTML 后推的（`wewrite publish -t tech-modern`，`aigc_footer: false`）。
- 2026-12-06 在手机宽度（375px）打开已发表文章《新手入门｜个人量化，从哪里开始？》核对：微信**保留** h2 的 `linear-gradient` 半宽下划线和分隔线渐变；正文区左右留白 20px；正文图被强制成 100% 宽。原先「渐变被剥掉」的判断不成立。

## What Changes
1. **公众号正文渲染器**（`wechat_official_render.render_article_html`，提案阶段叫 renderer v4）：输入 text.master.v2（studio.text.document.v1），输出只有内联样式的正文 HTML，不用 `<style>`，能过现有白名单 `original_html_blocks`。
   - 版式以 WeWrite tech-modern 的推送产物为基准（字号、行距、段距、颜色、h2 渐变下划线、分隔线逐项取值）。白名单为此放开 `background-image/size/position/repeat` 和 `linear-gradient()`，`url()` 仍然拒绝。
   - 覆盖所有块：标题 1–4 级、段落（加粗、斜体、链接、行内代码）、引用、导读卡（callout，三种 tone）、有序和无序列表、代码、分隔线、图片和图表（宽度 100%、居中、圆角、图注）。
   - 不加任何平台声明（不加「本文由 AI Content Studio 生成…」）。文末只放稿件自己的出处和免责。
   - 表格不进正文 schema：这次以图片插入（schema 不改）。
2. **交付链用同一份正文**：wechat.article 适配对没有引用（citations）的 text master，直接把渲染器输出放进 `html_template`，走现有的「原文 HTML」推送通道（renderer_version 仍记 "3"，没有另开版本号）。标题、导读卡、列表、行内标记都能进草稿箱。图片仍是 `aics-resource:<slot>` 占位，推送时换成微信图床地址。带引用的稿件照旧走段落通道。已有记录不受影响。
3. **预览接口**：`GET /api/v1/content-projects/{project_id}/units/{unit_id}/master-revisions/{master_id}/wechat-preview` 返回 `{title, html, images}`。`html` 就是推草稿箱的正文（带 `aics-resource:` 占位），页面再把占位换成本机图片字节。需要项目可读权限。
4. **审稿页**：稿件页「当前稿件」默认显示「公众号手机预览」，可切回「按段查看」。375px 宽（可切 390px）的 iframe，`sandbox` 不允许脚本，模拟微信正文区（左右 20px 留白、白底、标题）。只读，不改采用、定稿逻辑。

## 不做
- 不替用户采用、定稿、存稿件版本。这篇缺的 4 张图和 1 张表由内容创作 bot 通过平台工具补成新一版。
- 不推草稿箱、不发布。微信端对照用账号里已发表的知数Talk 文章。
- 不做暗色模式属性（`data-darkmode-*`）。
- 不改正文 schema（不加表格块）。

## 验收
- 用 Master 749 v3，加一份带 4 张图的测试数据（不存进平台），在 375px 和 390px 宽下：没有横向溢出，图片数量和顺序和稿件一致。
- 和 WeWrite tech-modern 产物同宽截图逐项对照，写出结论：标题层级、导读卡、字距行距、正文留白、图片尺寸和位置、表格（图片）、文末免责。
- 预览返回的 HTML 和交付的 `html_template` 完全相同；能过白名单。
