# Digisleuth Product Studio

Open `Digisleuth.code-workspace` in VS Code. Product code, tests, documentation and evidence are versioned in the existing General BIOS Git lineage.

Initial base: `0435a94c60ed3c831523f9515fb0e74473a7d640`, fetched from GitHub main on 10 December 2026. Dedicated branch: `product/expertise-compiler-v0.1`.

First active product: [business expertise compiler](products/expertise_compiler/README.md).

For each increment: bind the requirement and its source, edit the product, run its tests, inspect `git diff`, commit the implementation, record a revision-bound build, and commit its evidence. Add an Obsidian witness linked to the code revision and evidence digest. Keep failures and unresolved integration requirements visible.

VS Code tasks are manual and run only when selected. Opening the workspace runs no product, experiment or deployment. Research sources retain their existing standing. This workspace adds a product-development branch; it does not ratify architectural claims.
