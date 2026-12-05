# Build phone documents: master 749 v3 as-is, v3 + 4 test images, WeWrite baseline — same phone wrapper as the review page.
import base64, copy, html, json, sqlite3, sys
sys.path.insert(0, "/Users/mshengran/Project/AIContentStudio/apps/api")
from app.services.text_documents import canonical_payload
from app.services.wechat_official_render import render_article_html, original_html_blocks

IMG = "/Users/mshengran/Project/new_media/content/articles/drafts/quantwe/images/"
db = sqlite3.connect("file:/Users/mshengran/Project/AIContentStudio/apps/api/content_studio.db?mode=ro", uri=True)
payload = canonical_payload(json.loads(db.execute("select payload_json from content_master_revision where id=749").fetchone()[0]))

def phone(title, body):  # same as phoneDocument() in ArticleChainPanel.tsx
    t = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>html,body{margin:0;background:#fff;}body{padding:20px 20px 40px;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;font-size:16px;line-height:1.6;color:#333;-webkit-text-size-adjust:100%;}h1.wx-title{font-size:22px;line-height:1.4;font-weight:500;color:#222;margin:0 0 22px;}</style></head>'
            f'<body><h1 class="wx-title">{t}</h1><div id="js_content">{body}</div></body></html>')

def data(name):
    return "data:image/png;base64," + base64.b64encode(open(IMG + name, "rb").read()).decode()

open("v3.html", "w").write(phone(payload["title"], render_article_html(payload["document"])))

doc = copy.deepcopy(payload["document"])
pics = [("b4", "t1", "dividend-three-traps.png", "看软件股息率最容易踩中的三个坑"),
        ("b13", "t2", "dividend-exright-tax.png", "除息与红利税真相"),
        ("b21", "t3", "dividend-four-rules.png", "发给 Agent 就能跑的四条核验规矩"),
        ("b28", "t4", "zhishu_talk_card.png", "知数 Talk 名片")]
for after, key, _, alt in reversed(pics):
    i = next(n for n, b in enumerate(doc["blocks"]) if b["id"] == after)
    doc["blocks"].insert(i + 1, {"id": key, "type": "image", "material_revision_id": 1, "alt_text": alt})
body = render_article_html(doc)
assert [b["id"] for b in original_html_blocks(body) if b["kind"] == "image"] == ["t1", "t2", "t3", "t4"]
for _, key, name, _ in pics:
    body = body.replace(f'src="aics-resource:{key}"', f'src="{data(name)}"')
open("v3_with_images.html", "w").write(phone(payload["title"], body))

base = open("/Users/mshengran/Project/AIContentStudio/openspec/changes/wechat-article-mobile-preview/baseline-wewrite-tech-modern.html").read()
for name in ["dividend-three-traps.png", "dividend-exright-tax.png", "dividend-four-rules.png", "zhishu_talk_card.png"]:
    base = base.replace(f'src="./images/{name}"', f'src="{data(name)}"')
open("wewrite.html", "w").write(phone(payload["title"], base))
print("ok")

# Visual check of the lead card if the writer stores real line breaks (v3 stores a literal backslash-n).
fixed = copy.deepcopy(doc)
fixed["blocks"][0]["content"] = [{"text": r["text"].replace("\\n", "\n"), "marks": r["marks"]} for r in fixed["blocks"][0]["content"]]
fbody = render_article_html(fixed)
for _, key, name, _ in pics:
    fbody = fbody.replace(f'src="aics-resource:{key}"', f'src="{data(name)}"')
open("v3_fixed_card.html", "w").write(phone(payload["title"], fbody))
