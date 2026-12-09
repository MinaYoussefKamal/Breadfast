const checkoutForm = document.getElementById("checkout-form");
const checkoutMessage = document.getElementById("checkout-message");

if (checkoutForm && checkoutMessage) {
  const pickupTimeInput = checkoutForm.querySelector('[name="pickup_time"]');
  const customTimePicker = checkoutForm.querySelector("#custom-time-picker");
  const timeChips = [...checkoutForm.querySelectorAll(".time-chip")];
  const asapTime = () => {
    const time = new Date(Date.now() + 10 * 60 * 1000);
    return `${String(time.getHours()).padStart(2, "0")}:${String(time.getMinutes()).padStart(2, "0")}`;
  };
  const applyPickupTime = chip => {
    timeChips.forEach(item => item.classList.toggle("selected", item === chip));
    pickupTimeInput.value = chip.dataset.time === "ASAP" ? asapTime() : chip.dataset.time;
    if (customTimePicker) customTimePicker.value = chip.dataset.time === "ASAP" ? "" : chip.dataset.time;
  };
  timeChips.forEach(chip => chip.addEventListener("click", () => applyPickupTime(chip)));
  customTimePicker?.addEventListener("change", event => {
    if (!event.target.value) return;
    pickupTimeInput.value = event.target.value;
    timeChips.forEach(item => item.classList.remove("selected"));
  });
  applyPickupTime(timeChips.find(chip => chip.classList.contains("selected")) || timeChips[0]);
  fetch('/api/slots').then(r=>r.json()).then(data=>{const wrap=document.querySelector('.pickup-time-options');if(!wrap)return;wrap.innerHTML=data.slots.filter(x=>x.remaining_capacity>0).map((slot,i)=>`<button type="button" class="time-chip ${i===0?'selected':''}" data-time="${slot.pickup_time}">${slot.pickup_time}<small>${slot.remaining_capacity} left</small></button>`).join('');const chips=[...wrap.querySelectorAll('.time-chip')];chips.forEach(chip=>chip.addEventListener('click',()=>{chips.forEach(x=>x.classList.toggle('selected',x===chip));pickupTimeInput.value=chip.dataset.time; if(customTimePicker)customTimePicker.value=chip.dataset.time;}));if(chips[0]){pickupTimeInput.value=chips[0].dataset.time;}}).catch(()=>{});

  const savedName = localStorage.getItem("breadfast-student-name");
  const savedPlace = localStorage.getItem("breadfast-pickup-place");
  if (savedName) checkoutForm.elements.student_name.value = savedName;
  if (savedPlace) checkoutForm.elements.pickup_place.value = savedPlace;

  checkoutForm.addEventListener("submit", async event => {
    event.preventDefault();

    // Keep a direct reference before the async request. event.currentTarget
    // becomes null after the event handler yields to await.
    const formElement = event.currentTarget;
    const cart = window.BreadFast?.cart;

    if (!cart || cart.size === 0) {
      window.BreadFast.setMessage(checkoutMessage, "Add at least one item before placing your order.", "error");
      return;
    }

    const formData = new FormData(formElement);
    const payload = {
      student_name: String(formData.get("student_name") || "").trim(),
      student_email: String(formData.get("student_email") || "").trim(),
      apply_loyalty: formData.get("apply_loyalty") === "on",
      pickup_time: formData.get("pickup_time"),
      pickup_place: formData.get("pickup_place"),
      payment_method: formData.get("payment_method"),
      notes: String(formData.get("notes") || "").trim(),
      items: [...cart.entries()].map(([id, quantity]) => ({ id: Number(id), quantity: Number(quantity) }))
    };

    const submitButton = formElement.querySelector('button[type="submit"]');
    if (submitButton) submitButton.disabled = true;
    window.BreadFast.setMessage(checkoutMessage, "Submitting your order...");
    formElement.classList.add("is-submitting");

    try {
      const response = await fetch("/api/orders", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(payload)
      });

      const result = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(result?.error || `Order could not be placed (HTTP ${response.status}).`);
      }
      if (!result || !result.order_id) {
        throw new Error("The server response was incomplete. Check the server terminal.");
      }

      window.BreadFast.setMessage(checkoutMessage, `Order #${result.order_id} placed successfully. Total: ${window.BreadFast.money(result.total)}${result.discount ? ` · Loyalty saved ${window.BreadFast.money(result.discount)}` : ""}`, "success");
      if (result.tracking_token) {
        localStorage.setItem("breadfast-tracking-token", result.tracking_token);
        window.BreadFast.showTracking?.(result.tracking_token);
      }
      localStorage.setItem("breadfast-student-name", payload.student_name);
      localStorage.setItem("breadfast-pickup-place", payload.pickup_place);
      checkoutForm.hidden = true;
      const confirmation = document.getElementById("order-confirmation");
      document.getElementById("confirmation-details").textContent =
        `Order #${result.order_id} · ${payload.pickup_place} · pickup at ${payload.pickup_time}`;
      confirmation.hidden = false;
      document.getElementById("track-confirmed-order").onclick = () => {
        document.getElementById("close-cart")?.click();
        window.BreadFast.showTracking?.(result.tracking_token);
      };
      cart.clear();
      localStorage.removeItem("breadfast-cart");
      window.BreadFast.renderCart();
      formElement.reset();
    } catch (error) {
      window.BreadFast.setMessage(checkoutMessage, error instanceof TypeError
        ? "Could not contact the server. Make sure the Flask server is still running, then try again."
        : (error.message || "Could not place order. Please try again."), "error");
      console.error("BreadFast checkout failed:", error);
    } finally {
      if (submitButton) submitButton.disabled = false;
      formElement.classList.remove("is-submitting");
    }
  });
}
