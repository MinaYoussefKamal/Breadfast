window.BreadFast = window.BreadFast || {};
const CART_KEY = "breadfast-cart";
let savedCart = {};
try { savedCart = JSON.parse(localStorage.getItem(CART_KEY) || "{}"); } catch (error) { console.warn("Could not restore cart.", error); }
window.BreadFast.cart = new Map(Object.entries(savedCart).map(([id, quantity]) => [Number(id), Number(quantity)]));

function persistCart() {
  localStorage.setItem(CART_KEY, JSON.stringify(Object.fromEntries(window.BreadFast.cart)));
}

window.BreadFast.changeQuantity = function (id, change) {
  const cart = window.BreadFast.cart;
  const next = (cart.get(id) || 0) + change;
  if (next <= 0) cart.delete(id); else cart.set(id, next);
  persistCart();
  window.BreadFast.renderCart();
  window.BreadFast.renderMenu?.();
};

window.BreadFast.addToCart = function (id) {
  window.BreadFast.changeQuantity(id, 1);
};

window.BreadFast.renderCart = function () {
  const { menuItems, cart, escapeHtml, money } = window.BreadFast;
  const container = document.getElementById("cart-items") || document.getElementById("drawer-cart-items");

  // Ignore anything that is no longer on the menu so one bad id can't break the cart.
  const lines = [...cart.entries()]
    .map(([id, quantity]) => ({ id, quantity, item: menuItems.find(entry => entry.id === id) }))
    .filter(line => line.item);

  container.innerHTML = lines.length
    ? lines.map(({ id, quantity, item }) => `
      <div class="cart-line"><div class="cart-product"><img class="cart-thumb" src="/static/${escapeHtml(item.image || "")}" alt=""><span><strong>${escapeHtml(item.name)}</strong><small>${money(item.price)} each</small></span></div>
      <div class="quantity-control"><button type="button" data-action="minus" data-id="${id}" aria-label="Remove one ${escapeHtml(item.name)}">−</button><span>${quantity}</span><button type="button" data-action="plus" data-id="${id}" aria-label="Add one ${escapeHtml(item.name)}">+</button></div></div>`).join("")
    : '<p class="muted">Your cart is empty.</p>';

  const total = lines.reduce((sum, { item, quantity }) => sum + item.price * quantity, 0);
  document.getElementById("cart-total")?.replaceChildren(document.createTextNode(money(total)));
  document.getElementById("cart-subtotal")?.replaceChildren(document.createTextNode(money(total)));
  const checkoutCount = document.getElementById("checkout-item-count");
  if (checkoutCount) {
    const itemCount = lines.reduce((sum, line) => sum + line.quantity, 0);
    checkoutCount.textContent = `${itemCount} item${itemCount === 1 ? "" : "s"}`;
  }
  const cartBadge = document.getElementById("nav-cart-badge");
  if (cartBadge) {
    const itemCount = lines.reduce((sum, line) => sum + line.quantity, 0);
    cartBadge.textContent = `${itemCount} · ${money(total)}`;
  }
  document.querySelector(".cart-note")?.replaceChildren(document.createTextNode(lines.length
    ? `${lines.reduce((sum, line) => sum + line.quantity, 0)} item${lines.length === 1 ? "" : "s"} in your cart`
    : "Your cart is saved on this device."));

  container.querySelectorAll("button[data-action]").forEach(button =>
    button.addEventListener("click", () => {
      const id = Number(button.dataset.id);
      const next = (cart.get(id) || 0) + (button.dataset.action === "plus" ? 1 : -1);
      if (next <= 0) cart.delete(id); else cart.set(id, next);
      persistCart();
      window.BreadFast.renderCart();
      window.BreadFast.renderMenu?.();
    }));

  const drawer = document.getElementById("drawer-cart-items");
  if (drawer && drawer !== container) {
    drawer.innerHTML = container.innerHTML;
    drawer.querySelectorAll("button[data-action]").forEach(button => button.addEventListener("click", () =>
      window.BreadFast.changeQuantity(Number(button.dataset.id), button.dataset.action === "plus" ? 1 : -1)));
  }
  const drawerTotal = document.getElementById("drawer-total");
  if (drawerTotal) drawerTotal.textContent = money(total);
  const drawerShell = document.getElementById("cart-drawer");
  const checkoutButton = document.getElementById("drawer-checkout");
  drawerShell?.classList.toggle("has-items", lines.length > 0);
  if (checkoutButton) checkoutButton.disabled = lines.length === 0;
};

function setCartDrawer(open) {
  const drawer = document.getElementById("cart-drawer");
  const backdrop = document.getElementById("drawer-backdrop");
  if (!drawer || !backdrop) return;
  drawer.classList.toggle("is-open", open);
  if (!open) {
    drawer.classList.remove("is-checkout");
    const form = document.getElementById("checkout-form");
    const confirmation = document.getElementById("order-confirmation");
    if (form) form.hidden = false;
    if (confirmation) confirmation.hidden = true;
  }
  drawer.setAttribute("aria-hidden", String(!open));
  document.getElementById("open-cart")?.setAttribute("aria-expanded", String(open));
  backdrop.hidden = !open;
  document.body.classList.toggle("drawer-open", open);
}

document.getElementById("open-cart")?.addEventListener("click", () => setCartDrawer(true));
document.getElementById("close-cart")?.addEventListener("click", () => setCartDrawer(false));
document.getElementById("drawer-checkout")?.addEventListener("click", () => {
  const drawer = document.getElementById("cart-drawer");
  if (!window.BreadFast.cart.size) return;
  drawer?.classList.add("is-checkout");
  document.getElementById("checkout-form")?.scrollIntoView({ behavior: "smooth", block: "start" });
});
document.getElementById("drawer-backdrop")?.addEventListener("click", () => setCartDrawer(false));
