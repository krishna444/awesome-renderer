Career Pilot 4.7.4 | Private installation from frozen 4.7.2

Leave GitHub candidate.json unchanged. Skip the 4.7.3 installer. The verified claim is authoritative. cache-de.json contains 133 German drafts and optional short English presentation overrides tied to source fingerprints. The originals include official German certificate names. Generated translations are unverified. Keep these files private.

Extract CP474 inside the existing awesome-renderer directory beside compose.yml, compose.override.yml and pdf470.py. Check the URL and Gemma model in CP474/compose.474.yml. The renderer must reach that local server. The original 4.7.0 override, its mounted template and the writable /cache volume must be present. Run from awesome-renderer.

docker compose -f compose.yml -f compose.override.yml -f CP474/compose.474.yml config --quiet
docker compose -f compose.yml -f compose.override.yml -f CP474/compose.474.yml up -d --no-deps cv-renderer
docker compose exec -T cv-renderer python /app/check.py

The last command sends one short synthetic line per language to local Gemma on a cold cache. Inspect both results. A repeated lookup should report one hit. The legacy health endpoint still reports 4.7.0 for compatibility. Keep all three -f options on future up commands. To roll back use docker compose -f compose.yml -f compose.override.yml up -d --no-deps cv-renderer and reopen the saved 4.7.2 workflow. No image rebuild or repository changes.

Import Career-Pilot-474-Local.json as a new inactive n8n workflow. Assign the existing GitHub Header Auth credential in Load English source. Verify Deployment settings. Choose LOCAL:GEMMA and Standard. Multi is optional and needs provider credentials for cloud calls. The translation service uses the local model regardless of drafting provider. Avoid cloud drafting if evidence must remain local.

Run de first. Inspect Download PDFs > Binary. Then choose fr or es explicitly. Auto remains de/en. For fr/es the intermediate Review and download HTML and audit are English. Only the final Download PDFs node contains localized HTML and PDFs. Check outputLanguage and audit.translationCache. The wording, letter length and claims checks apply to the English draft. Review translated language, names, qualifications, job title, technology names and layout manually. The subject, prose and headings are translated. Names, links, company, job title in the CV banner, ISO date and technical skill lists are preserved. No country-specific formatting. Additional languages require adding locale labels and allowed codes in both the workflow and renderer.

To reuse results, pin Prepare PDF for one test vacancy and repeat Render PDF and Download PDFs. Unpin before changing vacancy or language. Exact repeats should show zero generated. The first run may be slow. The HTTP nodes allow 30 minutes. Gemma errors or invalid batches stop localized delivery. Overflow may withhold a PDF. Inspect Render PDF for errors. English and German keep the legacy PDF path inside the extended renderer.

The cache stores private translated text in /cache/strings474.db on the renderer volume. Keys include source text, target language, model, scope and revision. A source change causes a miss for changed text. To invalidate all generated translations change CACHE_DB to a fresh filename and recreate the service. Original German seeded entries match by ID and fingerprint. Missing German seed entries are translated when loading a German profile. For French and Spanish only final visible fragments are sent to the translator. Review new degrees and employment formatting when adding records. Use only a trusted private network.
