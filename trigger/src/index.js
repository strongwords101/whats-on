// Each morning, ask GitHub to run the daily workflow and send today's alert.
const REPO = "strongwords101/whats-on";
const WORKFLOW = "daily.yml";

async function startWorkflow(env) {
  const res = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "whats-on-trigger",
    },
    body: JSON.stringify({ ref: "main", inputs: { notify: "today" } }),
  });
  // GitHub answers 204 (no content) when the run has been started.
  if (res.status !== 204) {
    throw new Error(`GitHub refused the run: ${res.status} ${await res.text()}`);
  }
  console.log("Started today's What's On run.");
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(startWorkflow(env));
  },
};
