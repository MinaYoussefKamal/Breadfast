const ordersList = document.getElementById("orders-list");

const { escapeHtml } = window.BreadFast;
const KITCHEN_STATUSES = ["Preparing", "Ready", "Completed"];

async function loadOrders() {
  let orders;
  try {
    const response = await fetch("/api/orders");
    if (!response.ok) throw new Error("Orders request failed");
    orders = await response.json();
  } catch (error) {
    ordersList.innerHTML = '<div class="empty-state">Could not load orders. Check that the server is running, then press Refresh.</div>';
    return;
  }
  if (!orders.length) {
    ordersList.innerHTML = '<div class="empty-state">No orders yet. New student orders will appear here.</div>';
    return;
  }
  ordersList.innerHTML = orders.map(order => `
    <article class="order-card">
      <div class="order-top">
        <div><span class="order-number">ORDER #${order.id}</span><h3>${escapeHtml(order.student_name)}</h3></div>
        <span class="status status-${order.status.toLowerCase()}">${escapeHtml(order.status)}</span>
      </div>
      <ul>${order.items.map(item =>
        `<li>${escapeHtml(item.item_name)} × ${item.quantity} <span>${(item.unit_price * item.quantity).toFixed(2)} EGP</span></li>`
      ).join("")}</ul>
      <div class="order-details">
        <span>Pickup: ${escapeHtml(order.pickup_time)}</span>
        <span>Place: ${escapeHtml(order.pickup_place)}</span>
        <strong>Total: ${Number(order.total).toFixed(2)} EGP</strong>
      </div>
      <div class="order-actions">
        <label for="status-${order.id}">Update status</label>
        <select id="status-${order.id}" data-order-id="${order.id}">
          ${order.status === "Placed" ? '<option value="Placed" selected disabled>Placed (new)</option>' : ""}
          ${KITCHEN_STATUSES.map(status =>
            `<option value="${status}" ${order.status === status ? "selected" : ""}>${status}</option>`
          ).join("")}
        </select>
        <button class="button button-primary update-status" data-id="${order.id}">Save</button>
      </div>
    </article>`).join("");

  ordersList.querySelectorAll(".update-status").forEach(button => {
    button.addEventListener("click", async () => {
      const id = button.dataset.id;
      const status = document.getElementById(`status-${id}`).value;
      if (!KITCHEN_STATUSES.includes(status)) return; // "Placed" is only a label for new orders
      button.disabled = true;
      try {
        const result = await fetch(`/api/orders/${id}/status`, {
          method: "PATCH",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({status})
        });
        if (!result.ok) throw new Error("Update failed");
        loadOrders();
      } catch (error) {
        alert("Could not update this order. Please try again.");
        button.disabled = false;
      }
    });
  });
}

document.getElementById("refresh-orders").addEventListener("click", loadOrders);
loadOrders();
