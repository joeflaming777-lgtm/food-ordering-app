const revealItems = document.querySelectorAll(".reveal");

const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.16 }
);

revealItems.forEach((item) => observer.observe(item));

const storageKey = "quickbite-cart";
const cartItemsContainer = document.querySelector("#cart-items");
const cartSubtotal = document.querySelector("#cart-subtotal");
const cartCount = document.querySelector("#cart-count");
const cartDataField = document.querySelector("#cart-data");
const addToCartButtons = document.querySelectorAll(".add-to-cart");
const categoryButtons = document.querySelectorAll(".chip[data-category]");
const menuCards = document.querySelectorAll(".menu-card");
const paymentMethod = document.querySelector("#payment-method");
const paymentReference = document.querySelector("#payment-reference");
const shouldClearCart = document.body.dataset.clearCart === "true";

if (shouldClearCart) {
  window.localStorage.removeItem(storageKey);
}

let cart = loadCart();

function loadCart() {
  try {
    return JSON.parse(window.localStorage.getItem(storageKey) || "[]");
  } catch (_error) {
    return [];
  }
}

function saveCart() {
  window.localStorage.setItem(storageKey, JSON.stringify(cart));
}

function formatCurrency(value) {
  return `Rs. ${Math.round(value)}`;
}

function setPaymentHint() {
  if (!paymentMethod || !paymentReference) {
    return;
  }

  const hints = {
    cash: "Reference not needed for cash on delivery",
    card: "Enter the card number or last 12+ digits",
    upi: "Enter a UPI id such as student@upi",
  };

  paymentReference.placeholder = hints[paymentMethod.value] || "Card last digits or name@bank for UPI";
  paymentReference.required = paymentMethod.value === "card" || paymentMethod.value === "upi";
}

function updateCartField() {
  if (cartDataField) {
    cartDataField.value = JSON.stringify(
      cart.map((item) => ({
        menu_item_id: item.menu_item_id,
        quantity: item.quantity,
      }))
    );
  }
}

function cartTotal() {
  return cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
}

function renderCart() {
  if (!cartItemsContainer || !cartSubtotal || !cartCount) {
    return;
  }

  if (!cart.length) {
    cartItemsContainer.innerHTML = '<p class="empty-state">Your cart is empty. Add a dish to begin.</p>';
    cartSubtotal.textContent = "Rs. 0";
    cartCount.textContent = "0 items";
    updateCartField();
    saveCart();
    return;
  }

  cartItemsContainer.innerHTML = cart
    .map(
      (item) => `
        <article class="cart-item">
          <div>
            <strong>${item.name}</strong>
            <div class="cart-item-meta">
              <button class="quantity-button" type="button" data-action="decrease" data-id="${item.menu_item_id}">-</button>
              <span>${item.quantity}</span>
              <button class="quantity-button" type="button" data-action="increase" data-id="${item.menu_item_id}">+</button>
              <button class="remove-button" type="button" data-action="remove" data-id="${item.menu_item_id}">Remove</button>
            </div>
          </div>
          <strong>${formatCurrency(item.price * item.quantity)}</strong>
        </article>
      `
    )
    .join("");

  cartSubtotal.textContent = formatCurrency(cartTotal());
  cartCount.textContent = `${cart.reduce((sum, item) => sum + item.quantity, 0)} items`;
  updateCartField();
  saveCart();
}

function addToCart(button) {
  const menuItemId = Number(button.dataset.id);
  const name = button.dataset.name;
  const price = Number(button.dataset.price);

  const existing = cart.find((item) => item.menu_item_id === menuItemId);
  if (existing) {
    existing.quantity = Math.min(existing.quantity + 1, 10);
  } else {
    cart.push({
      menu_item_id: menuItemId,
      name,
      price,
      quantity: 1,
    });
  }
  renderCart();
}

function updateQuantity(menuItemId, action) {
  cart = cart
    .map((item) => {
      if (item.menu_item_id !== menuItemId) {
        return item;
      }
      const quantity =
        action === "increase" ? Math.min(item.quantity + 1, 10) : Math.max(item.quantity - 1, 1);
      return { ...item, quantity };
    })
    .filter((item) => !(item.menu_item_id === menuItemId && action === "remove"));

  renderCart();
}

function applyCategoryFilter(category) {
  categoryButtons.forEach((button) => {
    button.classList.toggle("is-active", button.dataset.category === category);
  });

  menuCards.forEach((card) => {
    const matches = category === "All" || card.dataset.category === category;
    card.hidden = !matches;
  });
}

addToCartButtons.forEach((button) => {
  button.addEventListener("click", () => addToCart(button));
});

cartItemsContainer?.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }

  const action = target.dataset.action;
  const menuItemId = Number(target.dataset.id);
  if (!action || !menuItemId) {
    return;
  }
  updateQuantity(menuItemId, action);
});

categoryButtons.forEach((button) => {
  button.addEventListener("click", () => applyCategoryFilter(button.dataset.category));
});

paymentMethod?.addEventListener("change", setPaymentHint);

async function pollTrackingPage() {
  const timeline = document.querySelector("#timeline");
  if (!timeline) {
    return;
  }

  const orderId = timeline.dataset.orderId;
  if (!orderId) {
    return;
  }

  try {
    const response = await fetch(`/api/orders/${orderId}`);
    if (!response.ok) {
      return;
    }
    const order = await response.json();
    document.querySelectorAll(".timeline-step").forEach((step) => {
      const stepStatus = step.getAttribute("data-status");
      const stepLog = order.status_log.find((entry) => entry.status === stepStatus);
      step.classList.toggle("done", Boolean(stepLog));
      step.classList.toggle("current", order.current_status === stepStatus);
      const paragraph = step.querySelector("p");
      if (paragraph) {
        paragraph.textContent = stepLog ? stepLog.updated_at : "Waiting for update";
      }
    });
  } catch (_error) {
    // Silently ignore polling errors for this classroom demo.
  }
}

setPaymentHint();
renderCart();
setInterval(pollTrackingPage, 8000);
