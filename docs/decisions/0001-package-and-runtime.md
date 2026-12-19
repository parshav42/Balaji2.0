# ADR 0001 — Package and first-run runtime

Status: Accepted for Phase 1.

Use a single installable Python distribution, a src layout and the existing modular monolith. Move existing modules into the package and ship the actual local dashboard as package data. Add small focused modules for hardware, model registry, runtime and setup. Introduce subpackages as their responsibilities grow in subsequent phases.

Persist settings under the user's application-data directory, with environment overrides for existing deployments. Preserve an existing checkout's SQLite database and allow it to be selected explicitly by path. New installations create a private database and settings file. Configuration is saved atomically and contains no credentials.

Use Ollama's existing loopback service when available. When an executable is present, a foreground Balaji session can start its own local Ollama process after approval and terminate that process when it exits. The managed process disables cloud features. Linux installation uses a verified upstream archive in a user-owned directory, with explicit approval and download progress. There is no privileged installer or automatic update.

Model recommendations use known quantized models with upstream manifest digests, actual available RAM, total RAM, reported discrete VRAM and disk capacity. Context and model residency are conservative defaults. Measurements and broader provider support belong to Phase 2. Speech and indexing capabilities will be expanded in their dedicated phases; the wizard reports their current readiness.
