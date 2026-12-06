const ordersList = document.getElementById("orders-list");

const { escapeHtml } = window.BreadFast;
const KITCHEN_STATUSES = window.BreadFast.orderStatuses.slice(1);
let allOrders = [];
const ACTION_LABELS = {
  Placed: "Start preparing",
  Preparing: "Mark ready for pickup",
  Ready: "Complete pickup",
  Completed: "Picked up & archived"
};

function renderOrders() {
  const selectedStatus = document.getElementById("status-filter").value;
  const orders = selectedStatus === "all" ? allOrders : allOrders.filter(order => order.status === selectedStatus);
  document.getElementById("active-count").textContent = allOrders.filter(order => order.status !== "Completed").length;
  if (!orders.length) {
    ordersList.innerHTML = '<div class="empty-state">No orders match this filter.</div>';
    return;
  }
  ordersList.innerHTML = orders.map(order => `
    <article class="order-card">
      <div class="order-top">
        <div><span class="order-number">ORDER #${order.id}</span><h3>${escapeHtml(order.student_name)}</h3></div>
        <div class="order-badges">${order.notes ? '<span class="has-note-badge">Has note</span>' : ""}<span class="status status-${order.status.toLowerCase()}">${escapeHtml(order.status)}</span></div>
      </div>
      <ul>${order.items.map(item =>
        `<li>${escapeHtml(item.item_name)} × ${item.quantity} <span>${(item.unit_price * item.quantity).toFixed(2)} EGP</span></li>`
      ).join("")}</ul>
      <div class="order-details">
        <span>Pickup: ${escapeHtml(order.pickup_time)}</span><span>Place: ${escapeHtml(order.pickup_place)}</span>
        <strong>Total: ${Number(order.total).toFixed(2)} EGP</strong>
      </div>
      ${order.notes ? `<div class="kitchen-note"><strong>⚠ KITCHEN NOTE:</strong><p>${escapeHtml(order.notes)}</p></div>` : ""}
      <div class="order-actions">
        <label for="status-${order.id}">Update status</label>
        <select id="status-${order.id}" data-order-id="${order.id}">
          ${order.status === "Placed" ? '<option value="Placed" selected disabled>Placed (new)</option>' : ""}
          ${KITCHEN_STATUSES.map(status => `<option value="${status}" ${order.status === status ? "selected" : ""}>${status}</option>`).join("")}
        </select>
        <button class="button button-primary update-status" data-id="${order.id}" ${order.status === "Completed" ? "disabled" : ""}>${ACTION_LABELS[order.status] || "Save"}</button>
      </div>
    </article>`).join("");
  ordersList.querySelectorAll(".update-status").forEach(button => {
    button.addEventListener("click", () => updateStatus(button));
  });
}

async function loadOrders() {
  try {
    const response = await fetch("/api/orders");
    if (!response.ok) throw new Error("Orders request failed");
    allOrders = await response.json();
    document.getElementById("last-updated").textContent = `Updated ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
    renderOrders();
  } catch (error) {
    ordersList.innerHTML = '<div class="empty-state">Could not load orders. Check that the server is running, then press Refresh.</div>';
  }
}

async function updateStatus(button) {
  const id = button.dataset.id;
  const status = document.getElementById(`status-${id}`).value;
  if (!KITCHEN_STATUSES.includes(status)) return;
  button.disabled = true;
  try {
    const result = await fetch(`/api/orders/${id}/status`, {
          method: "PATCH",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({status})
        });
    if (!result.ok) throw new Error("Update failed");
    await loadOrders();
  } catch (error) {
    button.disabled = false;
    document.getElementById("last-updated").textContent = "Could not update order";
  }
}

document.getElementById("refresh-orders").addEventListener("click", loadOrders);
document.getElementById("status-filter").addEventListener("change", renderOrders);
loadOrders();
