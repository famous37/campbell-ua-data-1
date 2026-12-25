# Additional Ukrainian medical readers

Verified deployment: GitHub Actions run 51738274496, 2026-12-25. Preserve the existing site plus `burn/`, `trauma/`, `strobel/` and `_reader_pdfjs/` on every future full Pages deployment. Each book has its own UI, local storage keys, source SHA-256, links, searchable native vector blocks, and `assets-index.json` with every published file hash. The underlying complete PDFs are private; prior temporary Drive copy permissions were closed and verified after transfer. Strobel was transferred as individually verified browser-only Git blobs, so no Drive sharing was needed. Its reproducible native data branch is `strobel-native-20261225` (57e10f1945d939f93beddfc37e98555ed0c257d5); `library/strobel_publish.py` integrates it with the existing verified layout.

## Safe maintenance

Use the newest fully verified Pages artifact (`github-pages`) as the baseline when available; do not restore or rerun older pre-library artifacts without preserving the published paths above. If the artifact has expired, retrieve each live book's `assets-index.json`, copy only the indexed published browser files and compare lengths and SHA-256, and retain `_reader_pdfjs/` from the matching shared Manual PDF.js asset index. Verify existing baseline hashes, link targets, page count and live rendering on mobile and desktop. The verified native staging artifact is not the private master file. Do not reopen any private PDF sharing without new user authorization.

- https://famous37.github.io/campbell-ua-data-1/burn/ao/?v=reader-722
- https://famous37.github.io/campbell-ua-data-1/trauma/ao/?v=reader-722

- https://famous37.github.io/campbell-ua-data-1/strobel/ao/?v=strobel-722-20261225 (1079 pages, 576 bookmarks, 4238 links; independently tested at 390 and 1280 px.)
