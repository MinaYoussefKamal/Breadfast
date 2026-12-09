# Sprint 4 Retrospective

## What went well
- The existing Flask/SQLite service structure was retained while adding the missing workflow stories.
- API validation and server-side pricing remain authoritative.
- Student tracking and the kitchen queue share the same order records.

## What to improve
- Add authentication/authorization before exposing manager and kitchen routes publicly.
- Move slot capacity and pickup windows into a manager-configurable database table.
- Add concurrency-focused integration tests for simultaneous checkouts.
- Replace polling with push notifications if the deployment needs real-time updates.

## Actions
- Keep acceptance criteria linked to automated tests.
- Run the full CI workflow before each release.
- Review accessibility and mobile layouts during the demo rehearsal.
