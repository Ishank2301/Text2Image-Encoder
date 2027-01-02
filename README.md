# Doc2Pixel

**[Live Demo](https://doc2pixel-ishank.vercel.app/)** | [Database health](https://doc2pixel-ishank.vercel.app/api/health)

Turn UTF-8 text into a square PNG. Type text or import a TXT or DOCX file, choose two distinct colors and a scale, then select **Encode** and download the image. To decode it, select the original colors and scale and open the unmodified PNG.

Each byte maps to eight colored blocks. Zero bits pad the final square, so text cannot contain NUL. The service accepts uploads up to 3 MiB. The DOCX main XML part has a 2 MiB limit. Decoded input text may use up to 128 KiB of UTF-8, with a lower text limit at large scales to keep images within 4096 pixels per side.

**Use non-sensitive examples.** The server processes uploads and text in memory and returns responses with caching disabled. Anyone with the image can recover the text.

## Next-stage engineering plan

[Engineering roadmap](ROADMAP.md) · Planned work and release criteria

1. **Hardening.** Check every scale boundary, registry entry and HTTP error path, including malformed DOCX and PNG uploads.
2. **Infrastructure and CI/CD.** Build a fresh registry and isolated release artifact in CI, then test the functions in Vercel preview.
3. **Observability and benchmarks.** Track processing time, peak memory, rejected inputs and byte-for-byte round trips without logging documents.
4. **Feature expansion.** Improve capacity guidance, accessible palettes and compatibility with older images.

## Service and database

The browser in `web/` calls Python functions under `api/`. They query a read-only SQLite database containing all 256 byte patterns and the capacity of each of ten scales. No user content is written to the database.

| Route | Result |
| --- | --- |
| GET /api/health | Database status, byte count and scale limits |
| POST /api/import | Text extracted from a UTF-8 or DOCX upload |
| POST /api/encode | PNG from raw UTF-8 text |
| POST /api/decode | Text from an original PNG |

Send the raw body with `X-Doc2Pixel: 1` and `X-Scale`. Use `X-One` and `X-Zero` for the two hex colors when encoding or decoding.

## Test and deploy

Use a fresh Python 3.11 virtual environment and run these commands from the repository root. Build the registry once per checkout. The builder refuses to overwrite an existing registry. Use a fresh external directory for every release.

```sh
python -m pip install -r requirements-api.txt
python build_registry.py
python -m unittest -v
python release.py ../doc2pixel-release
```

Deploy the generated directory to Vercel. It includes the web client, four Python functions, their dependencies and the generated SQLite database. Use `vercel dev` in that directory for local testing.

## Local Streamlit alternative

Install the separate Streamlit environment in another Python 3.11 virtual environment.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Created by Ishank Mishra. See [LICENSE](LICENSE).

## Container and delivery

Run `python release.py ../release` to regenerate the 256-entry registry in an empty directory. Compose mounts this catalog and the rest of the image read-only. Run `docker compose run --rm browser` for a generated Unicode DOCX → PNG → text test. The local router stays out of Vercel uploads.

Run `docker compose up --build --wait api` then `python check_release.py http://127.0.0.1:8000`. Set `APP_PORT` to change the loopback port. The API runs as UID 10001 with a read-only filesystem. `docker compose down` keeps named volumes.

The Verified delivery workflow runs checks on pull requests and the default branch. Only the allowlisted release is archived. To enable the gated deployment job, configure repository variables `VERCEL_PROJECT_ID` and `VERCEL_ORG_ID` and the production environment secret `VERCEL_TOKEN`. Leave them unset for CLI releases. Never put provider credentials in the image or build artifact.

Use the workflow's downloaded release directory for CLI deployment. Run `vercel deploy` there, verify the preview and deploy the same files with `vercel deploy --prod` to use production settings. For rollback, select the previous verified production deployment in Vercel and restore the entire release. Do not mix assets across versions.
