# Career Pilot CV renderer

This private bundle includes your profile.json and example cv-content.json. Keep them out of source control. The service runs as UID 10001 and must be able to read the profile. Restart after editing it. This private bundle includes your portrait in private/photo.png. Remove that file for a centered header without a photo. The trim in layout.tex hides the black bars on your specific image. Remove the trim and clip options for a different portrait.

Run from this directory on the Docker host. Place your exported cv-content.json here for the curl test.

    docker compose up -d --build
    curl -fsS http://127.0.0.1:8090/health
    curl -fsS -H 'Content-Type: application/json' --data-binary @cv-content.json http://127.0.0.1:8090/api/v1/cv/render -o cv.pdf

## n8n
Keep this unauthenticated service private. The host binding is loopback only. If n8n runs as a native process on the same host, use the curl URL. If n8n runs in Docker on the same host, attach cv-renderer to a shared user-defined Docker network. For example, identify the network with docker network ls and connect the renderer:

    docker network connect YOUR_N8N_NETWORK "$(docker compose ps -q cv-renderer)"

Repeat after a container recreation or declare the shared external network in Compose. Use http://cv-renderer:8090/api/v1/cv/render from that network. In queue mode the executing workers need network access too.

After Finalize CV, add an IF with boolean expression {{ $json.audit.readyForPreview === true }}. Connect true to HTTP Request. Set POST, Send Body on, JSON, Using JSON, expression {{ $json.finalCV }}. Under Response select File and output field data. Keep false for manual review. Download the PDF from Binary. No file upload or base64 conversion is needed.

## Scope
English two-page template for this CV schema, first three roles on page one. The service preserves the supplied summary and prints each selected job and project. Dates are formatted at month precision. Education periods and course labels use the current text conventions. It omits record IDs, groups and evidence metadata from display. No external API or AI calls. Review contact details, titles, summary and page fit before applying. HTTP 422 indicates invalid data, a compilation error or page/layout check failure. Inspect response details and shorten content if necessary. Only submit trusted workflow data. No user-supplied TeX templates.

## Template
Adapted from your Awesome-CV sources by Claud D. Park (https://github.com/posquit0/Awesome-CV), CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). The template adaptation uses the same license. The class retains its LPPL 1.3c license. Bundled fonts retain their respective licenses. The class uses bundled Roboto for the body, local FontAwesome and selected custom styles. The dynamic single-column layout replaces static sections with n8n JSON. The headline comes from profile.json. This endpoint accepts English only.
