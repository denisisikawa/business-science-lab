# Sculpted portfolio covers

The portfolio project covers use the same visual language as the approved LinkedIn series: matte burgundy architectural forms, restrained warm gold edges, soft studio light and generous negative space. Each subject represents the project's question; illustrations do not depict real infrastructure or measured results.

- Palette: near-black `#0b070d`, burgundy `#421429` and `#8c2548`, gold `#e1bf88`, cream `#f9efed`.
- Artwork: landscape 3:2; responsive WebP exports at 480 × 320 and 960 × 640. Nine pairs total approximately 320 KB. Original generations are not shipped to browsers.
- Typography: existing portfolio fonts; live HTML titles remain translatable and selectable. Cover titles range from 22 to 34 px, with a 24 px mobile override. Kicker/footer use 14 px.
- Composition: artwork above the title block; no text baked into images, no product logos, no quantitative claims. The same image is used on the Modernization Lab case page.
- Accessibility: illustrations are decorative in project summaries (`alt=""`, wrapper `aria-hidden="true"`); titles, disclosure controls, facts and links retain their semantics. Loading is lazy, intrinsic dimensions reserve space, and reduced-motion preferences remain supported.
- Scope: retain the existing portrait, project content, technical diagrams, filters and bilingual navigation. The portfolio project counter now matches the nine cards.

Generated with the built-in image tool, using the approved LinkedIn modernization cover solely as a style reference. The prompt set is saved in `assets/sculpted/art-direction.json`. Original SVG cover sources remain in repository history; no technical diagrams were replaced by these conceptual illustrations.

Validation: existing HTML/navigation/translation checks and JavaScript syntax checks pass. Both responsive exports were inspected for dimensions and asset existence; a contact sheet was reviewed visually. Browser layout QA was attempted but could not be completed: the in-app browser could not reach the local preview, and native browser control stopped because it could not confirm the current URL safely. Desktop/mobile rendering therefore remains a review item in the PR.
