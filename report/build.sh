#!/usr/bin/env bash
# Build the technical report: report/report.md -> report/report.html -> report/sudan-atlas-technical-report.pdf
# Needs pandoc, and Node with Playwright's Chromium.
set -euo pipefail
cd "$(dirname "$0")"
pandoc report.md --standalone --embed-resources --css style.css --metadata lang=en -o report.html
node -e '
const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto("file://" + process.argv[1] + "/report.html", { waitUntil: "load" });
  await page.pdf({ path: "sudan-atlas-technical-report.pdf", format: "A4", printBackground: true,
    displayHeaderFooter: true, headerTemplate: "<span></span>",
    footerTemplate: "<div style=\"font-size:8pt;width:100%;text-align:center;color:#666\"><span class=\"pageNumber\"></span></div>",
    margin: { top: "20mm", bottom: "20mm", left: "20mm", right: "20mm" } });
  await browser.close();
})();
' "$PWD"
rm report.html
echo "wrote report/sudan-atlas-technical-report.pdf"
