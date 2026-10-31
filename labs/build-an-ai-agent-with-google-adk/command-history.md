# Command history

Append commands and their relevant outputs here. Redact secrets before saving.

**Command history and output**

1. Created the project under `labs\build-an-ai-agent-with-google-adk\bloggeragent` with `requirements.txt` (`google-adk==2.2.0`, `python-dotenv`), `__init__.py`, `agent.py`, and a placeholder `.env` (`GOOGLE_API_KEY=your_api_key`; `.env` is git-ignored).

2. Created a virtual environment and installed dependencies (local Python 3.14.3):
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip show google-adk
```
```text
Name: google-adk
Version: 2.2.0
```

3. Verified the multi-agent definition loads (run from the lab folder, the ADK agents directory):
```powershell
.\bloggeragent\.venv\Scripts\python.exe -c "import bloggeragent.agent as a; print(a.root_agent.name, [t.name for t in a.root_agent.tools])"
```
```text
Blogger ['RobustBlogPlanner', 'RobustBlogWriter']
```

4. User added a Google AI Studio API key to `bloggeragent\.env` (presence confirmed without reading the value).

5. Started the ADK Web UI from the lab folder (the agents directory) as a detached process:
```powershell
Start-Process .\bloggeragent\.venv\Scripts\adk.exe -ArgumentList "web","--port","8000","."
```
```text
WARNING: The --reload flag is not supported on Windows ... Forcing --no-reload.
Uvicorn running on http://127.0.0.1:8000
```

6. Sent a test topic via the ADK API server (`/run`). Server log showed the agent loaded and the API key worked, but the first Gemini call was very slow:
```text
Loaded .env file for bloggeragent
Found root_agent in bloggeragent.agent
15:26:12 Sending out request, model: gemini-flash-latest, backend: GEMINI_API
15:30:01 POST .../models/gemini-flash-latest:generateContent "HTTP/1.1 200 OK"
15:30:02 Sending out request (planner tool call)
15:30:15 Client disconnected. Aborting agent run ... Root node Blogger was cancelled.
```
The test was interrupted by the user before the planner/writer finished; end-to-end output not yet observed.

7. Inspected the interrupted session via `GET /apps/bloggeragent/users/u1/sessions/[REDACTED_SESSION_ID]`. Only the root agent's first turn completed; it correctly called the planner tool. This call explains the output tokens shown in AI Studio usage:
```text
Blogger | CALL RobustBlogPlanner args={"request":"Why developers should use Docker for local database setups"}
usage: promptTokenCount=193 candidatesTokenCount=24 thoughtsTokenCount=105 totalTokenCount=322
state: {}  (no outline/post produced yet)
```

8. Timed a trivial "Reply with the word ok." request per model with a temporary `google-genai` probe script (deleted afterwards):
```text
gemini-flash-latest:      199.4s  out=1 thoughts=71
gemini-2.5-flash:         404 NOT_FOUND - no longer available to new users
gemini-3.8-flash:          97.6s  out=1 thoughts=68
gemini-3.5-flash:          21.5s  out=1 thoughts=85
gemini-flash-lite-latest:   1.2s  out=1 thoughts=None
```
Conclusion: the latency is model-side (thinking Flash models were very slow for this key at test time), not ADK, network, or the agent code.

9. Set `MODEL=gemini-flash-lite-latest` in `bloggeragent\.env` (user choice; key line left untouched), restarted `adk web`, and reran the test topic through `/run`:
```text
elapsed: 36s
Blogger | CALL RobustBlogPlanner -> RESP
Blogger | CALL RobustBlogWriter  -> RESP {"result":"ok"}
Blogger | TEXT (3 alternate titles + 2 tweet hooks)
state: blog_outline=3011 chars, validation_result="ok"
blog_post: "Acknowledged! Let me know if there's anything else you need."
LLM requests in run: 15
```
Bug: 15 calls = root 3 + planner loop 3x2 + writer loop 3x2, so both loops always ran to `max_iterations`. ADK's `LoopAgent` only exits early when a sub-agent escalates; the checkers just replied "ok" as text. On extra iterations the writer replied "Acknowledged!", overwriting the article in `blog_post`.

10. Fix (deviation from the codelab code): added ADK's built-in `exit_loop` tool to `OutlineValidationChecker` and `BlogPostValidationChecker` and told them to call it when validation passes. Restarted and reran:
```text
elapsed: 23s
Blogger | CALL RobustBlogPlanner -> RESP {"result":""}
Blogger | CALL RobustBlogWriter  -> RESP {"result":""}
Blogger | TEXT 735 chars (titles + hooks)
LLM requests: 7   (root 3 + planner 2 + writer 2: each loop exited after one pass)
state: blog_outline=2296 chars, blog_post=6069 chars (full article starting "## Why Developers Should Use Docker for Local Database Setup")
```
Remaining quirk: because `exit_loop` skips summarization, the tool results and `validation_result` are empty; the article lives in session state (`blog_post`), not in the chat reply.

## Phase: Cloud Run deployment

11. Found that `adk deploy cloud_run` runs `shutil.copytree` on the whole agent folder. Deploying `bloggeragent\` directly would ship `.env` (API key, plus a `MODEL` override that ADK loads with `override=True`) and `.venv` in the image. Wrote `infra\setup.ps1`, `infra\deploy.ps1` (stages only `agent.py`, `__init__.py`, `requirements.txt` in a temp folder), and `infra\cleanup.ps1`. All take `-ProjectId`; none change the active gcloud configuration.

12. Logged in with `gcloud auth login` (user-completed browser flow). Before login, no credentialed accounts existed. After login, one personal-looking account was active.

13. No accessible project had billing enabled. With the user's approval, linked the open credit billing account to the chosen project:
```powershell
gcloud billing projects link [REDACTED_PROJECT_ID] --billing-account [REDACTED_BILLING_ACCOUNT]
```
```text
billingEnabled: True
```

14. Ran project setup (APIs + IAM roles for the default compute service account):
```powershell
./infra/setup.ps1 -ProjectId [REDACTED_PROJECT_ID]
```
```text
Operation "operations/[REDACTED_OPERATION_ID]" finished successfully.
Updated IAM policy for project [REDACTED_PROJECT_ID].  (roles/cloudbuild.builds.builder)
Updated IAM policy for project [REDACTED_PROJECT_ID].  (roles/aiplatform.user)
```

15. First `./infra/deploy.ps1` attempt failed after creating the `cloud-run-source-deploy` Artifact Registry repo, before any Cloud Build ran (exit code 1; the detailed error was filtered out of the captured output). Likely IAM/API propagation right after setup, but this is unverified. The retry succeeded:
```text
Uploading sources...done
Building Container...done
Service [bloggeragent] revision [bloggeragent-00001-[REDACTED]] has been deployed and is serving 100 percent of traffic.
Service URL: https://[REDACTED_SERVICE_URL]
```

16. Smoke test: `/dev-ui/` returned 200 and `/list-apps` returned `bloggeragent`, but `/run` returned 500. Cloud Run error logs showed:
```text
google.genai.errors.ClientError: 403 PERMISSION_DENIED ... aiplatform.googleapis.com ... SERVICE_DISABLED
```
The codelab's API list omits Vertex AI, which the service needs because it runs with `GOOGLE_GENAI_USE_VERTEXAI=TRUE`. Added `aiplatform.googleapis.com` to `infra\setup.ps1` and re-ran it (idempotent), then waited about 60s.

17. Re-ran the end-to-end test against the deployed service (topic: Python asyncio for backend concurrency):
```text
elapsed: 63s
Blogger | CALL RobustBlogPlanner -> RESP   (called twice; empty tool result likely made the root retry)
Blogger | CALL RobustBlogWriter  -> RESP
Blogger | TEXT 10111 chars
state: blog_outline=3597 chars, blog_post=12580 chars ("# Mastering Python Asyncio for High-Performance Backend Concurrency")
```
Deployed agent verified working on Cloud Run with `gemini-3.5-flash` via Vertex AI.

## Phase: Cleanup

18. Removed the deployed resources and the IAM bindings added by setup:
```powershell
./infra/cleanup.ps1 -ProjectId [REDACTED_PROJECT_ID] -RemoveIamBindings
```
```text
Deleted service [bloggeragent].
Deleted repository [cloud-run-source-deploy].
Updated IAM policy for project [REDACTED_PROJECT_ID].  (removed roles/cloudbuild.builds.builder)
Updated IAM policy for project [REDACTED_PROJECT_ID].  (removed roles/aiplatform.user)
```

19. The codelab's cleanup misses the auto-created source staging bucket `gs://run-sources-[REDACTED_PROJECT_ID]-us-east1`. Deleted it with `gcloud storage rm --recursive` and added that step to `infra\cleanup.ps1`. Verified the project has no Cloud Run services, Artifact Registry repos, or buckets left. Enabled APIs were left on; they cost nothing when unused.

20. Unlinked billing to restore the project's pre-lab state:
```text
billingEnabled now: False
```

21. Stopped the local `adk web` server (port 8000 no longer listening) and deleted temp logs.

22. Credential cleanup: the pre-lab snapshot had 0 credentialed gcloud accounts. Revoked only the single account added by this lab's `gcloud auth login`. After revoking: 0 accounts, active configuration still `default`, and no ADC file present (ADC was never created).
