# Inference service

The static page submits one plain-text question to a Vercel Function. The function opens a named, persistent 4-vCPU Sandbox in the same project. Only the fixed inference script runs. The API passes the question on standard input. The worker still accepts one-time files from the previous deployment and unlinks them before inference. llama.cpp listens on loopback, then exits after the request. A lock serves one question at a time. The page distinguishes sample replies from generations. The public request API does not expose model loading options, shell commands or a public llama.cpp port.

## Running a separate instance

1. Create a Vercel project and verify its billing plan and current Sandbox allowances. This deployment used Hobby, 4 vCPUs, 8 GB of memory, one retained snapshot and a 300-second automatic timeout after setup. Review [Vercel quotas](https://vercel.com/docs/sandbox/pricing).
2. Install the pinned SDK. Use the Sandbox SDK under that project's credentials to create a named persistent Sandbox called `strategist-cpu`. Start with a 20-minute setup timeout, one retained snapshot and enough remaining data transfer to download the base once.
3. Run `install.sh` inside the Sandbox. Place `answer.py`, `topics.py`, `sync.py` and the [adapter converter](../adapter.py) in its `counsel` directory. Copy [edition.json](../edition.json) to `counsel/new.json`. Run `flock counsel/request.lock python3 counsel/sync.py` to verify and load the checkpoint. Set the five-minute timeout, stop the Sandbox and verify a fresh session can restore the files.
4. Set the allowed Space origins in `api/ask.mjs`. Deploy the function with `package.json` and `vercel.json` in the same project. Put the resulting production URL in `counsel.js` on the Space. Vercel project identity authorizes the function. No personal token belongs in the application or its client files.

The app is intended for a small demonstration. The shared free allocation can run out. CORS restrictions limit browser access but cannot authenticate callers. Do not submit confidential details.

For the automated equivalent of steps 2 and 3, sign in with the Vercel CLI, link the server directory to your own Hobby project and run the following from that directory. The operator script verifies the linked team plan, starts a new persistent sandbox, installs the pinned runtime and weights there, shortens the timeout and stops it. Check available quotas first. For later adapter updates, run `node sandbox.mjs sync` and stop the idle sandbox with `node sandbox.mjs stop`. The operator script is excluded from the Vercel deployment.

```sh
npm ci
node sandbox.mjs init
node sandbox.mjs status
```

## Keeping the demo available

From the linked server directory, `node firewall.mjs` checks the project's active limit. To install the [rule](rate-limit.json) on a new deployment, use `node firewall.mjs apply`. The script checks the Hobby plan and refuses to replace an existing rate limit. [Vercel's WAF](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting) counts POST requests to the question route per IP in fixed ten-minute windows, with five allowed per window. Shared networks can hit this together. Browser preflight requests are exempt. Browser-side feedback is advisory because a firewall response may lack CORS headers.

Inside the existing request lock, the inference worker records at most twelve start times, even across restarts of the same persistent sandbox. It admits at most twelve jobs in a rolling hour. A rejected job does not start llama.cpp. This protects against bursts across multiple addresses. These limits cannot guarantee uptime or a full month of free capacity. Run `python scripts/test_limits.py` from the project root for a local test.

## Aggregate topic counts

The worker classifies the question only after a complete answer passes the response checks. It increments one integer in a UTC date bucket under the existing inference lock. The rule-based classifier uses the category with the most matching distinct words. Ties use the order in [topics.py](topics.py), with unmatched questions grouped under Other. Counts approximate themes and can misclassify questions. Neither category nor counts are returned in the response.

The persistent Sandbox keeps `counsel/topics.json` privately. The counter contains only dates, topic names and numbers. It excludes question text, answers, IP addresses, visitor IDs and individual timestamps. The worker prunes days outside the last 30 UTC dates when it writes. The separate capacity ledger holds only the last twelve start times. Sandbox deletion or restoration can lose counts. Platform infrastructure may process request metadata independently. For that reason visitors should avoid sharing confidential information.

There is no public report endpoint. The [owner viewer](https://github.com/karthiksing05/sun-tzai/blob/main/scripts/analytics.mjs) authenticates with the local Vercel CLI and checks the user, confirmed team owner role, Hobby plan and linked project before reading the counter through the [Sandbox SDK](https://vercel.com/docs/sandbox/sdk/javascript). The browser receives only the resulting totals over a single-use, unguessable loopback link with caching disabled. Opening a report can briefly wake the Sandbox and uses the same free quota. It does not run inference.
