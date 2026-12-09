window.BreadFast = window.BreadFast || {};
window.BreadFast.menuItems = [];
window.BreadFast.menuFilter = { search: "", category: "All", availableOnly: true };

function itemCategory(item) {
  const text = `${item.name} ${item.description}`.toLowerCase();
  if (text.includes("sandwich")) return "Sandwiches";
  if (text.includes("juice") || text.includes("water")) return "Drinks";
  if (text.includes("fries")) return "Sides";
  if (text.includes("muffin") || text.includes("cake") || text.includes("cookie")) return "Desserts";
  return "Other";
}

function renderMenu() {
  const { escapeHtml, money } = window.BreadFast;
  const grid = document.getElementById("menu-grid");
  const { search, category } = window.BreadFast.menuFilter;
  const items = window.BreadFast.menuItems.filter(item =>
    (!search || `${item.name} ${item.description}`.toLowerCase().includes(search)) &&
    (category === "All" || itemCategory(item) === category) &&
    (!window.BreadFast.menuFilter.availableOnly || (item.available && Number(item.stock_qty) > 0)) &&
    (!document.getElementById("special-only")?.checked || item.is_special)
  );
  const cartQuantity = item => window.BreadFast.cart?.get(item.id) || 0;
  document.getElementById("menu-count").textContent = `${items.length} matching item${items.length === 1 ? "" : "s"}`;
  grid.innerHTML = items.length ? items.map(item => {
    const canOrder = item.available && Number(item.stock_qty) > 0;
    return `
    <article class="food-card ${canOrder ? "" : "is-sold-out"}"><div class="food-art">${item.image ? `<img src="/static/${escapeHtml(item.image)}" alt="${escapeHtml(item.name)}">` : `<span>${escapeHtml(item.emoji)}</span>`}<small>${escapeHtml(itemCategory(item))}</small>${item.is_special ? '<span class="special-badge">DAILY SPECIAL</span>' : ""}</div><div class="food-info">
    <div class="food-title"><div><h3>${escapeHtml(item.name)}</h3>${!canOrder ? '<span class="sold-out-badge">Sold out</span>' : ""}</div><strong>${money(item.price)}</strong></div>
    <p>${escapeHtml(item.description)}</p>
    ${canOrder ? `<small class="stock-hint">${item.stock_qty} available</small>` : ""}
    ${canOrder
      ? cartQuantity(item) > 0
        ? `<div class="card-cart-control"><button type="button" data-action="minus" data-id="${item.id}" aria-label="Remove one ${escapeHtml(item.name)}">−</button><span>${cartQuantity(item)} in cart</span><button type="button" data-action="plus" data-id="${item.id}" aria-label="Add one ${escapeHtml(item.name)}">+</button></div>`
        : `<button class="button button-primary add-button" type="button" data-id="${item.id}">+ Add to cart</button>`
      : `<span class="unavailable">Currently unavailable</span>`}
    </div></article>`;
  }).join("") : '<div class="empty-state">No menu items match your search. Try another category.</div>';
  grid.querySelectorAll(".card-cart-control button").forEach(button =>
    button.addEventListener("click", () => window.BreadFast.changeQuantity(
      Number(button.dataset.id), button.dataset.action === "plus" ? 1 : -1)));
  grid.querySelectorAll(".add-button").forEach(button =>
    button.addEventListener("click", () => window.BreadFast.addToCart(Number(button.dataset.id))));
}
window.BreadFast.renderMenu = renderMenu;

async function loadMenu() {
  const includeUnavailable = !window.BreadFast.menuFilter.availableOnly;
  const response = await fetch(includeUnavailable ? "/api/menu?include_unavailable=true" : "/api/menu");
  if (!response.ok) throw new Error("Menu request failed");
  window.BreadFast.menuItems = await response.json();
  const categories = ["All", ...new Set(window.BreadFast.menuItems.map(itemCategory))];
  const counts = Object.fromEntries(categories.map(category => [
    category,
    category === "All" ? window.BreadFast.menuItems.length : window.BreadFast.menuItems.filter(item => itemCategory(item) === category).length
  ]));
  document.getElementById("category-count").textContent = `${window.BreadFast.menuItems.length} items`;
  document.getElementById("category-filters").innerHTML = categories.map(category =>
    `<button class="filter-button ${category === "All" ? "active" : ""}" type="button" data-category="${category}"><span>${category === "All" ? "All Menu" : category}</span><span class="filter-count">${counts[category]}</span></button>`
  ).join("");
  document.querySelectorAll(".filter-button").forEach(button => button.addEventListener("click", () => {
    window.BreadFast.menuFilter.category = button.dataset.category;
    document.querySelectorAll(".filter-button").forEach(item => item.classList.toggle("active", item === button));
    renderMenu();
  }));
  document.getElementById("menu-search").oninput = event => {
    window.BreadFast.menuFilter.search = event.target.value.trim().toLowerCase();
    renderMenu();
  };
  document.getElementById("available-only").onchange = event => { window.BreadFast.menuFilter.availableOnly = event.target.checked; loadMenu().catch(() => {}); };
  document.getElementById("special-only").onchange = renderMenu;
  loadSlotStats();
  renderMenu();
  window.BreadFast.renderCart?.();
}

loadMenu().catch(() => {
  document.getElementById("menu-grid").textContent = "Could not load the menu. Please refresh.";
});

async function loadSlotStats(){try{const data=await (await fetch('/api/slots/stats')).json();const html=`<p class="muted">Busiest slot: ${data.busiest_slot ? `${data.busiest_slot.pickup_time} (${data.busiest_slot.booked_items} items)` : "No bookings"}</p>`+data.slots.map(s=>`<div class="slot-stat"><strong>${s.pickup_time}</strong><span>${s.booked_items}/${s.capacity} items · ${s.remaining_capacity} left</span><progress max="100" value="${s.utilization_pct}"></progress></div>`).join('');const target=document.getElementById('student-slot-stats');if(target)target.innerHTML=html;}catch(e){console.warn('Slot stats unavailable',e)}}
