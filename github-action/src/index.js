// Prism GitHub Action.
// Triggers a scan, polls until done, fails the workflow if the grade is
// below the configured minimum.

const core = require("@actions/core");

const GRADE_RANK = {
  "A+": 0, A: 1, "A-": 2,
  "B+": 3, B: 4, "B-": 5,
  "C+": 6, C: 7, "C-": 8,
  D: 9, F: 10,
};

async function main() {
  const domain = core.getInput("domain", { required: true });
  const minGrade = core.getInput("min-grade") || "B";
  const endpoint = (core.getInput("endpoint") || "https://prism.oriverse.world").replace(/\/$/, "");
  const secret = core.getInput("secret") || "";
  const timeoutSeconds = parseInt(core.getInput("timeout-seconds") || "180", 10);

  if (!(minGrade in GRADE_RANK)) {
    core.setFailed(`min-grade must be one of: ${Object.keys(GRADE_RANK).join(", ")}`);
    return;
  }

  core.info(`Triggering Prism scan for ${domain} (endpoint: ${endpoint})`);

  const triggerHeaders = { "Content-Type": "application/json" };
  if (secret) triggerHeaders["X-Prism-Secret"] = secret;

  const triggerRes = await fetch(`${endpoint}/api/scans`, {
    method: "POST",
    headers: triggerHeaders,
    body: JSON.stringify({ domain }),
  });
  if (!triggerRes.ok) {
    core.setFailed(`Failed to trigger scan: HTTP ${triggerRes.status}`);
    return;
  }
  const { scan_id } = await triggerRes.json();
  core.info(`Scan ${scan_id} queued. Polling for completion…`);

  const deadline = Date.now() + timeoutSeconds * 1000;
  let result;
  while (Date.now() < deadline) {
    await sleep(5000);
    const r = await fetch(`${endpoint}/api/scans/${scan_id}`);
    if (!r.ok) continue;
    const data = await r.json();
    if (data.status === "completed") {
      result = data;
      break;
    }
    if (data.status === "failed" || data.status === "timeout") {
      core.setFailed(`Scan ended with status: ${data.status}`);
      return;
    }
  }

  if (!result) {
    core.setFailed(`Scan did not complete within ${timeoutSeconds}s`);
    return;
  }

  const scanUrl = `${endpoint.replace("/api", "")}/scan/${scan_id}`;
  core.setOutput("grade", result.grade);
  core.setOutput("score", String(result.overall_score));
  core.setOutput("scan-url", scanUrl);

  core.info(`Result: grade=${result.grade} score=${result.overall_score}`);
  core.info(`Full report: ${scanUrl}`);

  if (GRADE_RANK[result.grade] > GRADE_RANK[minGrade]) {
    core.setFailed(
      `Grade ${result.grade} is below minimum ${minGrade}. See ${scanUrl} for details.`,
    );
    return;
  }

  core.info(`Grade ${result.grade} meets minimum ${minGrade}.`);
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

main().catch((err) => {
  core.setFailed(err.message ?? String(err));
});
