"""The review page's WeChat phone preview and the draft-box body are one rendered article."""

import pytest

from app.services.channel_adapters import AdapterUnavailable, TextChannelAdapter
from app.services.wechat_official_render import original_html_blocks, render_article_html

from test_f6e_freeze_v5 import HEADERS, _ready_source


def _runs(text, *marks):
    return [{"text": text, "marks": [{"type": mark} for mark in marks]}]


DOCUMENT = {"schema": "studio.text.document.v1", "citations": [], "blocks": [
    {"id": "lead", "type": "callout", "tone": "info", "content": _runs("核心导读\n口径坑：803 家\n税费坑：20% 红利税")},
    {"id": "p1", "type": "paragraph", "content": [*_runs("普通 "), *_runs("加粗", "bold"), *_runs(" 和 "), *_runs("code", "code")]},
    {"id": "h1", "type": "heading", "level": 2, "content": _runs("第一坑")},
    {"id": "img1", "type": "image", "material_revision_id": 11, "alt_text": "三个坑", "caption": "图一"},
    {"id": "h2", "type": "heading", "level": 3, "content": _runs("小节")},
    {"id": "q1", "type": "quote", "content": _runs("引用"), "attribution": "某人"},
    {"id": "l1", "type": "bullet_list", "items": [{"id": "i1", "content": _runs("甲")}, {"id": "i2", "content": _runs("乙")}]},
    {"id": "l2", "type": "ordered_list", "items": [{"id": "i3", "content": _runs("一")}]},
    {"id": "c1", "type": "code", "code": "a = 1\nb = 2", "language": "python"},
    {"id": "img2", "type": "chart", "material_revision_id": 12},
    {"id": "d1", "type": "divider"},
    {"id": "end", "type": "paragraph", "content": _runs("内容仅作科普，不构成投资建议。")},
]}


def _refs():
    return [{"material_revision_id": mid, "content_hash_snapshot": "a" * 64, "role": "inline_image", "slot_key": key,
             "sort_order": order, "placement": {"usage": "inline", "block_id": key}}
            for order, (key, mid) in enumerate([("img1", 11), ("img2", 12)])]


def test_every_block_renders_with_inline_styles_that_pass_the_official_allowlist():
    body = render_article_html(DOCUMENT)
    blocks = original_html_blocks(body)  # raises on anything the draft box would refuse
    assert [b["id"] for b in blocks if b["kind"] == "image"] == ["img1", "img2"]
    assert "<style" not in body and "class=" not in body and "url(" not in body
    assert "AI Content Studio" not in body and body.rstrip().endswith("内容仅作科普，不构成投资建议。</p>")
    assert body.index("核心导读") < body.index("第一坑") < body.index("aics-resource:img1") < body.index("aics-resource:img2")
    assert '<h2 style="font-size: 22px' in body and '<h3 style="font-size: 18px' in body
    assert "linear-gradient(90deg, #7c3aed 0%, #3b82f6 50%, transparent 50%)" in body  # tech-modern underline; WeChat keeps it
    assert 'font-weight: 700; line-height: 1.7; color: #2563eb' in body  # lead card title line
    assert '<strong style="font-weight: 700; color: #7c3aed">加粗</strong>' in body


def test_gradients_pass_but_urls_and_other_functions_do_not():
    original_html_blocks('<p style="background-image: linear-gradient(90deg, #7c3aed, transparent)">x</p>')
    for style in ["background-image: url(x.png)", "background-image: image-set(a)", "background: linear-gradient(red, blue)"]:
        with pytest.raises(ValueError):
            original_html_blocks(f'<p style="{style}">x</p>')


def test_draft_box_adaptation_is_the_rendered_body_and_keeps_structure():
    source = {"title": "震荡市都在看高股息", "document": DOCUMENT}
    adapted = TextChannelAdapter("wechat", "article").adapt(source, asset_refs=_refs(), evidence_refs=[])
    assert adapted["html_template"] == render_article_html(DOCUMENT)
    assert adapted["blocks"] == original_html_blocks(adapted["html_template"])
    wrong = _refs()
    wrong[1]["material_revision_id"] = 99
    with pytest.raises(AdapterUnavailable):
        TextChannelAdapter("wechat", "article").adapt(source, asset_refs=wrong, evidence_refs=[])


def test_preview_endpoint_returns_the_draft_box_body(client, db_session):
    project, unit, master = _ready_source(client, db_session, neutral=True)
    path = f"/api/v1/content-projects/{project}/units/{unit}/master-revisions/{master['id']}/wechat-preview"
    response = client.get(path, headers=HEADERS)
    assert response.status_code == 200, response.text
    adapted = TextChannelAdapter("wechat", "article").adapt(master["payload"], asset_refs=[], evidence_refs=[])
    assert response.json()["html"] == adapted["html_template"]
    assert response.json()["images"] == [] and response.json()["title"] == master["payload"]["title"]
    assert client.get(path.replace(f"/{master['id']}/", f"/{master['id'] + 999}/"), headers=HEADERS).status_code == 404
