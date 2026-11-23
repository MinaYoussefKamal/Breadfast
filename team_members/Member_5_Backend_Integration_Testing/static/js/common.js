// Shared helpers used by every page. Loaded first from base.html.
window.BreadFast = window.BreadFast || {};

window.BreadFast.escapeHtml = value =>
  String(value).replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char]));

window.BreadFast.money = value => `EGP ${Number(value).toFixed(2)}`;
