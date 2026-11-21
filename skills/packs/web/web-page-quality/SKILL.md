---
name: web-page-quality
description: Make any web page or front end look finished and work on desktop and phone - layout, typography, contrast, links, images and responsiveness - and prove it with check_page. Use after building or changing any HTML page, landing page or web UI, and when the user says it looks broken, plain or unstyled.
roles: [builder, critic]
checks:
  - check_page reports no problems at desktop and phone sizes (no overflow, no broken links or anchors, no missing images, contrast at least 4.5:1 for body text).
  - Every in-page link (#id) points at an id that exists, and every button or link does something.
  - The page has a real visual design (type scale, spacing, colour) and was looked at in a screenshot.
---

# Web page quality

1. **Structure:** semantic HTML (`header`, `nav`, `main`, `section`, `footer`), one `h1`, a `<meta name="viewport" content="width=device-width, initial-scale=1">`, a `lang` attribute.
2. **Design system first:** define colours, type sizes and spacing as CSS variables in `:root`, then use them. Body text 16-18px, line-height 1.5-1.7, max width ~65-75ch for text.
3. **Contrast:** body text 4.5:1 or more against its background, large text 3:1. Quiet buttons still need readable text.
4. **Links:** every `href="#x"` needs an element with `id="x"`. Forms need labels.
5. **Images:** real images with `alt`, `width`/`height` or `aspect-ratio`, `object-fit: cover`; no broken paths (paths are relative to the HTML file).
6. **Responsive:** test at 390px wide. No horizontal scroll, tap targets ≥ 44px, stacked layouts on narrow screens.
7. **Check:** run `check_page` on the file, fix every problem it lists, run it again until clean. Look at the screenshot it saves and fix anything that looks unfinished.
