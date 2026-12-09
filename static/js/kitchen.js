const ordersList = document.getElementById("orders-list");

const { escapeHtml } = window.BreadFast;
const KITCHEN_STATUSES = window.BreadFast.orderStatuses.slice(1);
let allOrders = [];
const ACTION_LABELS = {
  Placed: "Start preparing",
  Preparing: "Mark ready for pickup",
  Ready: "Complete pickup",
  Completed: "Picked up & archived",
  Cancelled: "Cancelled"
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
        <select id="status-${order.id}" data-order-id="${order.id}" ${order.status === "Completed" || order.status === "Cancelled" ? "disabled" : ""}>
          <option value="${({Placed:"Preparing",Preparing:"Ready",Ready:"Completed"})[order.status] || ""}" selected>${({Placed:"Preparing",Preparing:"Ready",Ready:"Completed"})[order.status] || "No further action"}</option>
        </select>
        <button class="button button-primary update-status" data-id="${order.id}" ${order.status === "Completed" || order.status === "Cancelled" ? "disabled" : ""}>${ACTION_LABELS[order.status] || "Save"}</button>
      </div>
      ${order.status === "Placed" ? `<button class="button button-outline cancel-order" data-id="${order.id}">Cancel order</button>` : ""}
    </article>`).join("");
  ordersList.querySelectorAll(".update-status").forEach(button => button.addEventListener("click", () => updateStatus(button)));
  ordersList.querySelectorAll('.cancel-order').forEach(button=>button.addEventListener('click',async()=>{const r=await fetch(`/api/orders/${button.dataset.id}/cancel`,{method:'POST'});if(r.ok)loadOrders();else alert((await r.json()).error)}));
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

async function loadKitchenExtras(){try{const [menu,slots]=await Promise.all([fetch('/api/menu?include_unavailable=true').then(r=>r.json()),fetch('/api/slots/stats').then(r=>r.json())]);const root=document.getElementById('kitchen-menu-list');if(root)root.innerHTML=menu.map(i=>`<div class="menu-admin-row"><strong>${escapeHtml(i.name)}</strong><span>${Number(i.price).toFixed(2)} EGP</span><label>Stock <input type="number" min="0" value="${i.stock_qty}" data-stock="${i.id}"></label><label><input type="checkbox" data-available="${i.id}" ${i.available?'checked':''}> Available</label><label><input type="checkbox" data-special="${i.id}" ${i.is_special?'checked':''}> Special</label><button data-save="${i.id}" class="button button-outline">Save</button><button data-delete="${i.id}" class="button button-outline">Remove</button></div>`).join('');root?.querySelectorAll('[data-save]').forEach(b=>b.onclick=async()=>{const id=b.dataset.save;const payload={stock_qty:Number(root.querySelector(`[data-stock="${id}"]`).value),available:root.querySelector(`[data-available="${id}"]`).checked,is_special:root.querySelector(`[data-special="${id}"]`).checked};const r=await fetch(`/api/menu/${id}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});if(r.ok)loadKitchenExtras();else alert((await r.json()).error)});root?.querySelectorAll('[data-delete]').forEach(b=>b.onclick=async()=>{if(confirm('Remove this menu item?')){await fetch(`/api/menu/${b.dataset.delete}`,{method:'DELETE'});loadKitchenExtras()}});const target=document.getElementById('kitchen-slot-stats');if(target)target.innerHTML=`<p class="muted">Busiest slot: ${slots.busiest_slot ? `${slots.busiest_slot.pickup_time} (${slots.busiest_slot.booked_items} items)` : "No bookings"}</p>`+slots.slots.map(x=>`<div class="slot-stat"><strong>${x.pickup_time}</strong><span>${x.booked_items}/${x.capacity} · ${x.utilization_pct}%</span><progress max="100" value="${x.utilization_pct}"></progress></div>`).join('');}catch(e){console.error(e)}}
document.getElementById('add-menu-form')?.addEventListener('submit',async e=>{e.preventDefault();const d=new FormData(e.currentTarget);const r=await fetch('/api/menu',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(d))});if(r.ok){e.currentTarget.reset();loadKitchenExtras()}else alert((await r.json()).error)});loadKitchenExtras();

setInterval(loadOrders, 7000);
