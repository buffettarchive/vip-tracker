# koreanstocks design system

Reference: finviz.com, dark theme only, measured at a 1440px viewport in December 2026.
The owner's instruction is to match Finviz in layout, components and color, with Korean stock data.
We do not copy Finviz's logo, name, copy or images. The code tokens live in `docs/fv.css`.

## Color

| Token | Value | Role |
|---|---|---|
| `--bg` | #22262f | Page background, table cells |
| `--bar` | #353945 | Header and navigation bar |
| `--input` | #2c303b | Search field, dropdowns, row hover |
| `--line` | #4c5263 | Card borders, table rules, active nav item |
| `--foot` | #14161d | Footer background |
| `--tx` | #f3f3f5 | Primary text |
| `--tx2` | #c3c6d0 | Table headers, secondary text |
| `--mut` | #a3a8b9 | Labels, status text |
| `--mut2` | #676f85 | Footer text, placeholders |
| `--link` | #57aefb | Tickers, links, insider buy rows |
| `--btn` | #2f91ef | Primary button, focus ring |
| `--up` | #34c062 | Positive change text |
| `--dn` | #fb5057 | Negative change text |
| `--dn2` | #fd8487 | Insider sale rows, decline labels |
| `--upbar` / `--dnbar` | #00a449 / #fb5057 | Market breadth bars |

Heatmap scale from -3% to +3%: #e01427, #993938, #853c3c, #743d3f, #414554 (0%), #3e5f50, #3f704f, #3f814d, #3c924a, #36a446, #2bb642, #12c93b.

## Typography

One family: IBM Plex Sans (Pretendard for Hangul on /ko/).

| Use | Size / line | Weight |
|---|---|---|
| Body default | 16 / 24 | 400 |
| Search input | 14 / 20 | 400 |
| Tables, nav, panel titles | 12 / 16 | 400, nav 500, titles 600 |
| Breadth labels | 10 / 14 | 500 |
| Logo wordmark | 29 / 32 | 700 |

Numbers use tabular figures.

## Spacing and layout

Content width: 1359px for the header, 1425px for page content, with a 3px side gutter.
Header 46px, navigation bar 34px, nav items 28px tall with 6px 8px padding.
Table rows 22px. Card padding 6px. Gap between columns 16px.

## Shape

Radius 6px for cards, inputs and tables; 4px for nav items and bar ends. No shadows except dropdowns and tooltips.

## Components

- Header: wordmark, 380px search with icon, language links on the right.
- Navigation: Home, Screener, Maps, Groups, Insider. Market status with a dot and KST time on the right.
- Signal tables: Ticker, Last, Change, Volume, Signal. Tickers and signals in link blue.
- Breadth cards: two labels, a 6px three-part bar.
- Heatmap: sector boxes with uppercase sector labels, squarified tiles, white bold labels, hover tooltip.
- Insider tables: buy rows in link blue, rounded bordered table.
- Footer: link row, delay note, copyright.

## Imagery

No photos or illustrations. Charts and heatmaps are drawn on canvas.
