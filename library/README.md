# Additional Ukrainian medical readers

Verified deployment: GitHub Actions run 51747412958, 2026-12-25 (build and deployment successful). Predecessor polished deployment: run 51741917509; initial Strobel deployment: run 51738274496. Preserve the existing site plus `burn/`, `trauma/`, `strobel/` and `_reader_pdfjs/` on every future full Pages deployment. Each book has its own UI, local storage keys, source SHA-256, links, searchable native vector blocks, and `assets-index.json` with every published file hash. The underlying complete PDFs are private; prior temporary Drive copy permissions were closed and verified after transfer. Strobel was transferred as individually verified browser-only Git blobs, so no Drive sharing was needed. Its polished native data branch is `strobel-polished-20261225` (d59475c9584c0c3bbab49ce7a8de5ca5e8c1ea61), source SHA-256 `1f71f581087ef870a89c6bc4cd28a55a432cf39ac169cf207fc0f05ed9fe3d40`. The current `.github/workflows/publish-strobel-reader.yml` normalizes 14 residual bibliography search headings, verifies unchanged citation bodies, and checks all 45 PDF chunks against the previous polished deployment before publishing. Other readers are preserved byte-for-byte.

## Safe maintenance

Use the newest fully verified Pages artifact (`github-pages`) as the baseline when available; do not restore or rerun older pre-library artifacts without preserving the published paths above. If the artifact has expired, retrieve each live book's `assets-index.json`, copy only the indexed published browser files and compare lengths and SHA-256, and retain `_reader_pdfjs/` from the matching shared Manual PDF.js asset index. Verify existing baseline hashes, link targets, page count and live rendering on mobile and desktop. The verified native staging artifact is not the private master file. Do not reopen any private PDF sharing without new user authorization.

- https://famous37.github.io/campbell-ua-data-1/burn/ao/?v=reader-722
- https://famous37.github.io/campbell-ua-data-1/trauma/ao/?v=reader-722

- https://famous37.github.io/campbell-ua-data-1/strobel/ao/?v=strobel-722-20261225 (1079 pages, 576 bookmarks, 4238 links; independently tested at 390 and 1280 px.)
