# Evidence index

The retained screenshots and MP4 show the implemented application using the committed City of Calgary source snapshot. They are actual automated browser interactions, not design mockups or a manual development recording.

| File | What it shows |
|---|---|
| [City overview](screenshots/city-overview.png) | Full city geometry and park catalogue |
| [Bowness detail](screenshots/bowness-detail.png) | Selected park, measured overlap and source lineage |
| [Source quality](screenshots/source-quality.png) | Exclusions and union-versus-sum reconciliation |
| [Natural-area filter](screenshots/natural-area-filter.png) | Filtered record list with city context |
| [Tiny contact](screenshots/subprecision-contact.png) | A positive natural-area contact below the reporting precision is explicitly identified |
| [Mobile map](screenshots/mobile-map.png) | 390 px map and searchable catalogue |
| [Mobile detail](screenshots/mobile-detail.png) | Scrollable selected-record drawer |
| [Walkthrough](recordings/walkthrough.mp4) | Actual automated desktop selection, layer and quality interactions |
| [Cartographic report](../reports/map-review.pdf) | Two rendered and visually inspected pages |

[Browser assertions and screenshot hashes](../tests/browser-validation.json), [independent reconciliation](../tests/reference-validation.json) and [final validation](../tests/final-validation.json) retain the checks behind these views. The MP4 is silent; it is an interaction capture, not a narrated presentation.
