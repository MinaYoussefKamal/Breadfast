# Member 4 Kitchen

Owns the kitchen queue screen and its browser logic. Jira: SCRUM-16 (View Incoming Orders Queue). Uses GET /api/orders and PATCH /api/orders/<id>/status from Member 5.

## Your assigned files
- `templates/kitchen.html`
- `static/js/kitchen.js`

## Team rule
Do not edit another member’s owned files without coordinating first. Test your part in the complete BreadFast project before opening a pull request.

Note: this script uses `window.BreadFast.escapeHtml` / `money` from `static/js/common.js` (owned by Member 5, loaded by `base.html`).
