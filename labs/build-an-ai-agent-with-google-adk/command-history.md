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
