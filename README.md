# Handover360 for Schools

A staff-only class handover workspace. Teachers record class context, syllabus coverage, routines, contacts, teaching materials and pending duties. The incoming teacher accepts or requests changes; an optionally assigned coordinator gives final approval. Readiness rules flag missing information. Search and activity history are backed by the database.

## Run locally

Python 3.10+; run `python app.py` and open http://127.0.0.1:5000. The Windows launch scripts are also included. Register two teacher accounts, then create a handover with the incoming teacher's username. For coordinator registration set SCHOOL_COORDINATOR_INVITE to a private, strong random value in the environment before launching. Share it only with the intended staff member. Demo mode is local-only.

## Deploy on Render and Vercel

Both platforms run the same WSGI backend, forms, authorization logic and relational schema. For shared accounts and records on both URLs, provision one PostgreSQL database and set the SAME pooled TLS-enabled DATABASE_URL on both platforms. Never commit the connection string. Users sign in separately on each domain.

- Render: import render.yaml as a Blueprint; review its paid Starter service and disk costs. The disk preserves existing SQLite deployments. Set DATABASE_URL in the service environment to use shared PostgreSQL instead. Existing SQLite data is not automatically copied to PostgreSQL.
- Vercel: Framework Other, repository root, default build and output settings. Deploy main. vercel.json routes to api/index.py. Set DATABASE_URL (or POSTGRES_URL) in production environment variables and redeploy. Without it, only the landing page is available.
- Optional: set the same private SCHOOL_COORDINATOR_INVITE in both environments to permit coordinator registration.
- Check /health for database reachability. Create two fictional staff accounts, submit a complete record and test acceptance, then sign in on the other domain to confirm persistence.

## Testing

`python -m unittest test_school` runs the WSGI workflow against a temporary SQLite database by default. To test PostgreSQL, set DATABASE_URL to a **disposable test database**, install requirements.txt and run the same test. Never run tests against production. Tests generate fictional staff accounts and records. 

## Scope and safety

This is a staff workflow pilot, not a student information system. Do not enter student names, marks, medical or disciplinary details, or upload student records. Access is restricted to assigned staff; school membership verification, institutional SSO, password recovery, malware scanning, data retention controls and an independent security audit are not implemented. Use fictional data until these are addressed. The search assistant is deterministic, not generative AI. Existing generic handovers can be updated with class metadata; their existing content is retained, but may need manual rewriting for school use. Database schema additions are non-destructive; back up before migration.


## Continuity tracking
- The Task tracker in the navigation shows all authorized handover activities, sorted by deadline, with search and status filters.
- Tasks can reference a prerequisite in the same handover. Circular links and completion before a prerequisite are rejected.
- The status is calculated from persisted completion and deadline records in the configured school time zone (HANDOVER_TIMEZONE, default Asia/Kolkata). Blocked overdue tasks are counted in both the overdue and blocked totals. Due soon means within the next seven calendar days, excluding blocked activities.
- Incoming teachers can complete tasks after acceptance. Each completion records a UTC timestamp; activity history remains available.
- Each handover offers a JSON export of its context, knowledge, missing fields, activities, document inventory and audit history. File contents must be downloaded individually.
- Tests cover authentication, approval, access restrictions and prerequisite enforcement. Run python -m unittest test_school against an isolated test database, never against production.
