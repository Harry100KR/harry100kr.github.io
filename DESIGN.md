# Design

Status: in use since 2026-12-25.

## Direction

An engineering report. Large plain type, a quiet page and figures that carry the finding. No decoration that could be removed without losing meaning: no gradients, glows, badges, icon tiles or section numbers.

- **Outcome:** a reader can tell within one screen what was found and whether to keep reading.
- **Trade-off:** we accept a plainer first impression to get faster reading.
- **What makes it ours:** every post opens with its results and closes with the evidence behind them. The pixel radio and the violet and mint come from the GitHub profile.

Studied on 2026-12-25: the blogs of Vercel, Stripe, Cloudflare, Linear and PlanetScale. We took the measure, the body size, the ink-coloured titles and figures with direct labels. We did not take card grids, monospaced chrome or oversized titles.

## Colour

Tokens live in `src/styles/theme.css`.

| Token | Role |
| --- | --- |
| `background`, `surface` | Page, and the panels that hold code and figures |
| `foreground`, `muted-foreground` | Text, and secondary text |
| `accent` | Links, focus, current section, main series in a figure |
| `mark` | The second series or event in a figure. Nowhere else |
| `muted` | Fill of the "In short" box and inline code |
| `border` | Hairlines |

Text pairs were calculated in both themes: body text is at least 14:1, secondary text at least 5.6:1, accent text at least 5.8:1.

## Type

Mona Sans for text, Google Sans Code for code. Common ligatures are off because Mona Sans joins "ti".

| Use | Size |
| --- | --- |
| Home headline | 44px to 72px, weight 600 |
| Page and post title | 36px, 48px from 640px wide |
| Section heading | 26px to 28px |
| Body | 17px, 18px from 640px wide, line height 1.7 |
| Meta, captions, contents | 15px |

## Layout

- Page frame 1088px. Every page starts on the same left edge.
- Reading column 624px, at most 83 characters a line, measured on the first post.
- From 1024px the contents list sits on the right and stays in view. Below that it is a closed panel above the post.
- Radius 12px for panels, 6px for small controls. No shadows.
- Lists are rows with hairlines, not cards.

## Post anatomy

Title, description, date and reading time, "In short", body, "Evidence", share and edit links. The writing rules are in `.claude/skills/blog-post/SKILL.md`.
