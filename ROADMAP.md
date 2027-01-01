# Doc2Pixel engineering roadmap

[Setup and current behavior](README.md) · [Live application](https://doc2pixel-ishank.vercel.app/) · [Health](https://doc2pixel-ishank.vercel.app/api/health)

The browser calls four Python functions. `service.py` uses a read-only SQLite registry for byte patterns and scale capacities. Existing tests cover Unicode round trips, a DOCX sample and several invalid inputs. The output is a reversible visual encoding and offers no confidentiality.

The following work is planned. Complete each phase’s acceptance checks before promoting the next release.

## Phase 1 · Immediate hardening and technical debt

- [x] Validate all 256 mappings and ten computed capacities against `build_registry.py`. Have `release.py` reject a stale registry in a reused output directory. Preserve the previous verified artifact on failure.
- [x] Extend `test_service.py` and `test_codec.py` with multibyte text exactly at capacity and one byte over, forbidden NULs, equal colors, invalid scale, truncated PNG and DOCX missing the main XML part.
- [x] Exercise the actual handlers in `api/` with incorrect request headers, oversized uploads and unavailable registries. Distinguish format and size errors in `web/codec.js` while preserving user input for correction.

**Acceptance** Round trips preserve UTF-8 bytes at all ten scales. Invalid requests reliably produce the documented 403, 413 or 422 outcomes, an unavailable registry returns 503, and responses disable caching.

**Phase 1 verification** — Validated registry mappings and capacity boundaries. Distinguished invalid, oversized and unavailable requests. 8 tests, release build and live API checks.

## Phase 2 · Production infrastructure and CI/CD

- [ ] Add a multi-stage Dockerfile with a dependency and registry builder followed by a non-root HTTP test image. Provide a small local router over the existing handlers. Use `docker-compose.yml` to run it with the registry mounted read-only and a browser test service.
- [ ] Add GitHub Actions for Ruff, JavaScript syntax checks, `python build_registry.py`, `python -m unittest -v` and `python release.py ../doc2pixel-release` in a fresh checkout. Verify the release file list and registry contents.
- [ ] Deploy that artifact to Vercel preview. Test import, encode, download and decode from the browser and verify headers. Keep the previous web assets, handlers and registry together for rollback.

**Acceptance** Produce a working build without Streamlit or external credentials. A DOCX containing Unicode completes the same round trip in the local stack and preview. Only the approved release files ship.

## Phase 3 · Observability and benchmarking

- [ ] Add structured request ID, operation, scale, size bucket, duration and error category to `service.py`. Keep filenames, uploaded data, text, images and color selections out of logs.
- [ ] Benchmark ASCII, multilingual and emoji inputs at small, half-capacity and near-limit sizes for every scale. Track peak memory, p95 conversion time, output size and byte mismatches. Record runtime and Pillow version.

**Acceptance** Require zero mismatches on accepted fixtures. Flag any peak-memory increase above 15% on a fixed runner and verify redaction with a distinctive synthetic test string.

## Phase 4 · Advanced feature expansion

- [ ] Use the server’s scale capacities for an accessible live UTF-8 byte counter and a suggested scale before upload. Explain why a larger block size may reduce capacity.
- [ ] Add high-contrast palette presets and an optional settings export that contains only codec version, scale and palette. Keep original PNGs decodable by manual settings.

**Acceptance** A keyboard-only user can recover an older image, change scale and export settings without including document content. The browser’s limit matches the service for all ten scales.
