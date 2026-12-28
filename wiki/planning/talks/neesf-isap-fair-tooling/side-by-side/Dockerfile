# F-UJI 4.0.1 as published, plus the headless browser that its README requires
# ("playwright install chromium") and that the published image omits. Without
# this step the published image exits at start-up. Nothing else is changed.
FROM ghcr.io/pangaea-data-publisher/fuji@sha256:2108f2e2f52fed4cc0f58f22d47644c5d015c5c66f3886e2440e216c533e6a9a
RUN python3 -m playwright install --with-deps chromium
