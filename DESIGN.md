---
name: CE Coach
description: A calm, colourful SaaS workspace for preparing Career Episode drafts. Left sidebar, a navy accent, pastel tags that carry state, a step line, drafts shown as a white page, with the Sources one button away in a tab of their own.
colors:
  ink: "#1B1F2A"
  ink-2: "#4A5160"
  ink-3: "#667085"
  page: "#FFFFFF"
  soft: "#F6F7F9"
  soft-2: "#EEF0F4"
  line: "#E7E9EE"
  line-strong: "#D5D9E1"
  brand: "#1F4B7A"
  brand-deep: "#163A5F"
  brand-tint: "#E7EDF5"
  brand-text: "#163A5F"
  green: "#1A7F4B"
  green-tint: "#DFF4E7"
  green-text: "#146C3F"
  rose: "#E5484D"
  rose-tint: "#FFE8EA"
  rose-text: "#B42318"
  orange: "#F76B15"
  orange-tint: "#FFE9D6"
  orange-text: "#9A3B00"
  lime: "#6F8600"
  lime-tint: "#EEF6C4"
  lime-text: "#4A5700"
  sky: "#2F80D1"
  sky-tint: "#E1F0FF"
  sky-text: "#0A5AA6"
  gray: "#8B93A3"
  gray-tint: "#EEF0F4"
  gray-text: "#4A5160"
  violet: "#8157E0"
  violet-tint: "#F0E9FD"
  violet-text: "#5233A8"
  pink: "#D6409F"
  pink-tint: "#FDE7F1"
  pink-text: "#A32463"
  teal: "#14A090"
  teal-tint: "#DAF3EF"
  teal-text: "#0B655E"
typography:
  title:
    fontFamily: "Schibsted Grotesk, Albert Sans, system-ui, sans-serif"
    fontSize: "34px"
    fontWeight: 800
    lineHeight: 1.1
    letterSpacing: "-0.015em"
  client-name:
    fontFamily: "Schibsted Grotesk, Albert Sans, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 800
    lineHeight: 1.1
    letterSpacing: "-0.015em"
  step-title:
    fontFamily: "Schibsted Grotesk, Albert Sans, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    lineHeight: 1.25
  section-title:
    fontFamily: "Schibsted Grotesk, Albert Sans, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.3
  stat-number:
    fontFamily: "Schibsted Grotesk, Albert Sans, system-ui, sans-serif"
    fontSize: "26px"
    fontWeight: 800
    lineHeight: 1
  body:
    fontFamily: "Albert Sans, Segoe UI, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  ui-small:
    fontFamily: "Albert Sans, Segoe UI, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: "20px"
  label:
    fontFamily: "Albert Sans, Segoe UI, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 650
    lineHeight: "20px"
  tag:
    fontFamily: "Albert Sans, Segoe UI, system-ui, sans-serif"
    fontSize: "12.5px"
    fontWeight: 650
    lineHeight: 1
  draft:
    fontFamily: "Literata, Georgia, Times New Roman, serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.75
rounded:
  tag: "8px"
  button: "8px"
  nav-item: "9px"
  field: "10px"
  callout: "12px"
  panel: "14px"
  run: "16px"
  paper: "18px"
  pill: "999px"
spacing:
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "24px"
  xl: "38px"
  page-x: "48px"
components:
  button-primary:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.page}"
    rounded: "{rounded.button}"
    height: "36px"
    padding: "0 14px"
  button-primary-hover:
    backgroundColor: "{colors.brand-deep}"
  button-secondary:
    backgroundColor: "{colors.page}"
    textColor: "{colors.ink}"
    rounded: "{rounded.button}"
    height: "36px"
    padding: "0 14px"
  button-tertiary:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.button}"
    height: "34px"
    padding: "0 8px"
  tag:
    backgroundColor: "{colors.gray-tint}"
    textColor: "{colors.gray-text}"
    rounded: "{rounded.tag}"
    height: "24px"
    padding: "0 10px 0 8px"
  callout:
    backgroundColor: "{colors.lime-tint}"
    textColor: "{colors.ink}"
    rounded: "{rounded.callout}"
    padding: "12px 16px"
  run-panel:
    backgroundColor: "{colors.brand-tint}"
    rounded: "{rounded.run}"
    padding: "20px 22px"
  stat-tile:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    padding: "16px 20px"
  sources-panel:
    backgroundColor: "{colors.soft}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.panel}"
    padding: "20px 24px 22px"
  field:
    backgroundColor: "{colors.page}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
  paper:
    backgroundColor: "{colors.page}"
    textColor: "{colors.ink}"
    rounded: "{rounded.paper}"
    padding: "40px 48px 28px"
---

# Design System: CE Coach

<!-- impeccable:design-map -->
Name: CE Coach
Colors: primary: brand #1F4B7A; neutral: ink #1B1F2A; state-done: green #1A7F4B; state-critical: rose #E5484D; state-stopped: orange #F76B15; state-blank: lime #6F8600; state-figure: sky #2F80D1 (+1 more in the sidecar)
Fonts: Schibsted Grotesk (title, client-name, step-title, section-title, stat-number); Albert Sans (body, ui-small, label, tag); Literata (draft)
Spacing: xs 8px, sm 12px, md 16px, lg 24px, xl 38px, page-x 48px
Radius: tag 8px, button 8px, nav-item 9px, field 10px, callout 12px, panel 14px, run 16px, paper 18px, pill 999px
North Star: "The Quiet Workbench"
Rules:
- The One Accent Rule. Navy marks the single main action and the step that is up next.
- The Role Rule. Each state hue keeps one meaning on every screen.
- The Three Values Rule. A hue is always tint plus strong plus dark.
- The Level Rule. Review flags carry a level (critical, high, low), most serious first, shown as ranked level tags in the reasons list and the client list cell.
- The Quiet Sources Rule. Sources are reference, not review.
- The Three Voices Rule. Headings and numbers in Schibsted Grotesk, interface in Albert Sans, draft text in Literata.
- The Flat Page Rule. Only the draft paper is lifted.
Elevation:
- Lift: 0 1px 2px rgba(16,24,40,.05), 0 8px 28px rgba(16,24,40,.07)
- Selected nav: 0 1px 2px rgba(16,24,40,.08)
- Focus ring on fields: 0 0 0 4px #E7EDF5
Don't:
- Don't use emojis, glyph icons or dots as status.
- Don't put the app in a grid of boxed cards or draw it as a sheet with heavy frames.
- Don't use an identity hue (brand, sky, violet, pink, teal on avatars and section icons) to mean done, failed or stopped.
- Don't use rose for "stopped" or orange for "failed".
- Don't add shadows to anything but the draft paper and the selected nav item.
- Don't show vendor, model or token details on working screens (PRODUCT.md).
Do:
- Do show every state as a pastel tag with a Lucide icon and a word, with the hue from the role list.
- Do keep one navy call to action per view.
- Do use `icon()` from `style.py` and `ICONS` in `icons.py` (Lucide, ISC licence) for every icon.
- Do keep text on a tint in the dark value of that hue.
- (+4 more)
Map: ui_next/style.py
Map: ui_next/app.py
Map: docs/BRAND.md
Map: docs/brand-sheet.html
Map: ui_next/static/fonts
Full: .impeccable/design-full.md (read a section when you need its detail)
