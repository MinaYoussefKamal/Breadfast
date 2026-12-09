window.BreadFast = window.BreadFast || {};

const trackingPanel = document.getElementById("order-tracking");
const trackingDetails = document.getElementById("tracking-details");
const trackingMessage = document.getElementById("tracking-message");
const trackerSteps = [...document.querySelectorAll("#status-tracker li")];
let trackingTimer;

function renderTracking(order) {
  const statusIndex = window.BreadFast.orderStatuses.indexOf(order.status);
  trackingDetails.innerHTML = `
    <div class="tracking-summary"><strong>Order #${order.id}</strong><span>${window.BreadFast.money(order.total)}</span></div>
    <p class="muted">Pickup at <strong>${window.BreadFast.escapeHtml(order.pickup_place)}</strong> · ${window.BreadFast.escapeHtml(order.pickup_time)}</p>
    ${order.notes ? `<div class="customer-note"><strong>Special instructions received</strong><p>${window.BreadFast.escapeHtml(order.notes)}</p></div>` : ""}
    <div class="tracking-items">${order.items.map(item => `
      <div class="tracking-item">${item.image ? `<img src="/static/${window.BreadFast.escapeHtml(item.image)}" alt="">` : ""}<span><strong>${item.quantity} × ${window.BreadFast.escapeHtml(item.item_name)}</strong><small>Prepared fresh for pickup</small></span><strong>${window.BreadFast.money(item.unit_price * item.quantity)}</strong></div>
    `).join("")}</div>`;
  trackerSteps.forEach((step, index) => {
    step.classList.toggle("complete", index < statusIndex);
    step.classList.toggle("current", index === statusIndex);
  });
  window.BreadFast.setMessage(trackingMessage, order.status === "Completed"
    ? "This order has been completed. Thanks for ordering with BreadFast!"
    : order.status === "Ready" ? "Your order is ready for pickup." : `Your order is ${order.status.toLowerCase()}.`);
}

async function loadTracking(token) {
  if (!token) return;
  if (document.hidden) return;
  trackingPanel.hidden = false;
  try {
    const response = await fetch(`/api/orders/track/${encodeURIComponent(token)}`);
    const result = await response.json().catch(() => null);
    if (!response.ok) throw new Error(result?.error || "Order tracking is unavailable.");
    renderTracking(result);
    const notes = await fetch(`/api/notifications?tracking_token=${encodeURIComponent(token)}`).then(r=>r.json()).catch(()=>[]);
    const notificationBox = document.getElementById("tracking-notifications");
    if (notificationBox) notificationBox.innerHTML = notes.map(n=>`<p>${window.BreadFast.escapeHtml(n.message)}</p>`).join("");
    if (result.status === "Completed" || result.status === "Cancelled") {
      clearInterval(trackingTimer);
    }
  } catch (error) {
    window.BreadFast.setMessage(trackingMessage, error.message, "error");
    clearInterval(trackingTimer);
  }
}

window.BreadFast.showTracking = token => {
  window.scrollTo({ top: trackingPanel.offsetTop - 90, behavior: "smooth" });
  loadTracking(token);
  clearInterval(trackingTimer);
  trackingTimer = setInterval(() => loadTracking(token), 7000);
};

document.getElementById("refresh-tracking")?.addEventListener("click", () =>
  loadTracking(localStorage.getItem("breadfast-tracking-token")));

const savedTrackingToken = localStorage.getItem("breadfast-tracking-token");
if (savedTrackingToken) window.BreadFast.showTracking(savedTrackingToken);

async function loadStudentHistory(){const email=document.getElementById('history-email')?.value.trim();if(!email)return;try{const [orders,notes]=await Promise.all([fetch('/api/orders?email='+encodeURIComponent(email)).then(r=>r.json()),fetch('/api/notifications?email='+encodeURIComponent(email)).then(r=>r.json())]);const h=document.getElementById('student-history');if(h)h.innerHTML=orders.map(o=>`<div class="history-row"><strong>Order #${o.id}</strong><span>${o.status} · ${window.BreadFast.money(o.total)}</span></div>`).join('')||'<p>No orders found.</p>';const n=document.getElementById('student-notifications');if(n)n.innerHTML=notes.map(x=>`<p>${window.BreadFast.escapeHtml(x.message)}</p>`).join('')||'<p>No notifications.</p>';}catch(e){console.error(e)}}
document.getElementById('load-history')?.addEventListener('click',loadStudentHistory);
