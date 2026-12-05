## 1. 渲染
- [x] 1.1 用 WeWrite tech-modern 产物定版式基准（数值表写进 findings）
- [x] 1.2 `render_article_html`：全部块类型、内联样式、过白名单、不加平台声明
- [x] 1.3 单测：每种块、白名单、无声明、图片占位

## 2. 交付链
- [x] 2.1 wechat.article 适配放开结构；`build_article_render` 对 text master 产出 v4
- [x] 2.2 `validate_article_render` 认 v4；v1–v3 旧记录不受影响
- [x] 2.3 单测：Master 749 v3 能生成 v4，`html_template` 等于渲染器输出

## 3. 预览
- [x] 3.1 预览接口（权限、图片地址替换）及单测：预览与 v4 只差图片地址
- [x] 3.2 审稿页「公众号手机预览」375/390 iframe sandbox

## 4. 核验
- [x] 4.1 Playwright：375/390 无横向溢出、图片数量和顺序
- [x] 4.2 同宽截图对照 WeWrite 产物和已发表文章，写逐项结论
- [x] 4.3 全量测试，单独 commit，不推送
