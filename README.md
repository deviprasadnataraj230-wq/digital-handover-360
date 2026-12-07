# Handover360 Premium

A full-stack Python handover workspace with persistent SQLite users, sessions, knowledge, tasks, documents and approval history. The knowledge assistant uses deterministic rules and record-based keyword search (not generative AI).

## Local use
Python 3.10+ (3.13 recommended). Run `python app.py` and open http://127.0.0.1:5000. On Windows, START_PREMIUM.bat launches on port 5001. START_DEMO.bat is a separate optional local sample database; never publish that database.

Register a successor first, sign out, then register an outgoing role holder. Use the successor's exact username to create a handover. Fill knowledge fields, add an activity with deadline and dependency if high priority, submit after 100% readiness, then sign in as the successor to review or request revision and approve.

## Render deployment
Use the Blueprint in render.yaml (paid Starter service plus persistent disk). Review pricing before deploying. Connect this GitHub repository in the Render dashboard. The build installs Gunicorn; the start command binds to the Render PORT and serves the WSGI application. The health check is /health. HANDOVER_DB points at /var/data/handover.db; the attached disk is mounted at /var/data. All real records, including attachments, are stored there. Secure cookies are enabled; demo accounts are disabled. No live credentials or database are committed.

For a temporary free preview, create a Python web service manually instead of the Blueprint, use the same build and start commands, set HANDOVER_DB=/tmp/handover.db, HANDOVER_SECURE_COOKIE=1, HANDOVER_DEMO=0. Data will be lost on restart or redeploy; use fictional records only. Vercel's serverless filesystem is not appropriate for this SQLite application without a database migration.

## Tests
Run python test_workflows.py for isolated HTTP workflow tests. Run python test_hosted.py for WSGI checks (when present).

## Important limits
This is a pilot, not a security-certified enterprise service. No email verification, password recovery, SSO, organization tenancy, malware scanning or generative AI. Before handling real sensitive organizational data, implement those controls, enforce storage and request quotas, review authorization, test backups/restoration, add monitoring and conduct independent security and browser/accessibility QA. Never commit a database, secrets or private uploaded documents. 
