window.BreadFast = window.BreadFast || {};
window.BreadFast.cart = new Map();

window.BreadFast.addToCart = function (id) {
  const cart = window.BreadFast.cart;
  cart.set(id, (cart.get(id) || 0) + 1);
  window.BreadFast.renderCart();
};

window.BreadFast.renderCart = function () {
  const { menuItems, cart, escapeHtml, money } = window.BreadFast;
  const container = document.getElementById("cart-items");

  // Ignore anything that is no longer on the menu so one bad id can't break the cart.
  const lines = [...cart.entries()]
    .map(([id, quantity]) => ({ id, quantity, item: menuItems.find(entry => entry.id === id) }))
    .filter(line => line.item);

  container.innerHTML = lines.length
    ? lines.map(({ id, quantity, item }) => `
      <div class="cart-line"><div><strong>${escapeHtml(item.name)}</strong><small>${money(item.price)} each</small></div>
      <div class="quantity-control"><button type="button" data-action="minus" data-id="${id}" aria-label="Remove one ${escapeHtml(item.name)}">−</button><span>${quantity}</span><button type="button" data-action="plus" data-id="${id}" aria-label="Add one ${escapeHtml(item.name)}">+</button></div></div>`).join("")
    : '<p class="muted">Your cart is empty.</p>';

  const total = lines.reduce((sum, { item, quantity }) => sum + item.price * quantity, 0);
  document.getElementById("cart-total").textContent = money(total);

  container.querySelectorAll("button[data-action]").forEach(button =>
    button.addEventListener("click", () => {
      const id = Number(button.dataset.id);
      const next = (cart.get(id) || 0) + (button.dataset.action === "plus" ? 1 : -1);
      if (next <= 0) cart.delete(id); else cart.set(id, next);
      window.BreadFast.renderCart();
    }));
};
