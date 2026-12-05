## ADDED Requirements

### Requirement: One WeChat article body for review and draft push
The platform SHALL render a text.master.v2 article without citations into one WeChat article body that uses inline styles only, passes the official HTML allowlist, and follows the 知数Talk published layout (WeWrite tech-modern as WeChat displays it). The review preview and the draft-box push SHALL use the same body; the preview SHALL only swap `aics-resource:` image placeholders for local image bytes in the page. The body SHALL NOT add any platform or AI-generation statement.

#### Scenario: A draft with headings and a lead card
- **WHEN** a text master with level-2 headings, a callout and bold runs is rendered
- **THEN** the body keeps every block in order with inline styles, and the wechat.article adapter accepts it instead of returning source_structure_requires_explicit_mapping

#### Scenario: Preview equals the draft-box body
- **WHEN** the preview endpoint's HTML and the wechat.article adaptation of the same master are compared
- **THEN** the preview HTML equals the adaptation's `html_template`

### Requirement: Phone-width preview on the review page
The review page SHALL show a read-only WeChat phone preview of the article at 375 px wide, switchable to 390 px, in a sandboxed iframe that runs no scripts.

#### Scenario: Images and width on a phone
- **WHEN** an article with four inline images is previewed at 375 px
- **THEN** all four images appear in source order within the width and the page does not scroll horizontally
