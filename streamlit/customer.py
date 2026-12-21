# The customer side, used by several pages:
#   - sign in with a name and a phone number (the phone number tells one customer
#     from another, and the delivery driver needs it)
#   - the cart (the dishes in the customer's order)
#   - the dish card and the order progress line
import re
import streamlit as st

STATUSES = ["New", "Preparing", "Delivered"]
STATUS_EMOJI = {"New": "🧾", "Preparing": "👨‍🍳", "Delivered": "🛵"}


# ---------- Sign in ----------
# `then` and `args` say what to do right after signing in. For example:
#     sign_in_form("menu_signin", then=add_to_cart, args=(dish, 2))
# -> the customer signs in, then the 2 dishes are added to the cart.
def sign_in(prefix, then=None, args=()):
    """Called when a sign-in form is sent."""
    name = st.session_state[f"{prefix}_name"].strip()
    digits = re.sub(r"\D", "", st.session_state[f"{prefix}_phone"])  # keep only the digits
    if not name or len(digits) < 8:
        st.session_state.sign_in_error = "Please enter your name and a phone number (at least 8 digits)."
        return
    st.session_state.sign_in_error = ""
    st.session_state.customer = {"name": name.title(), "phone": digits}
    if then:
        then(*args)


def sign_out():
    st.session_state.customer = None


def sign_in_form(prefix, then=None, args=()):
    """A small form asking who is ordering. `prefix` keeps the keys of each form different."""
    with st.form(f"{prefix}_form"):
        st.markdown("**👤 Who is ordering?**")
        st.caption("Just once: we use your name and phone number to deliver your order "
                   "and to find your orders later.")
        st.text_input("Your name", key=f"{prefix}_name", placeholder="e.g. Awa Koné")
        st.text_input("Phone number", key=f"{prefix}_phone", placeholder="e.g. 07 07 12 34 56")
        st.form_submit_button("Continue ➜", on_click=sign_in, args=(prefix, then, args))
    if st.session_state.sign_in_error:
        st.warning(st.session_state.sign_in_error)


# ---------- Cart ----------
# The cart is a list of dicts: [{"name": "Pizza Royale", "price": 7000, "qty": 2}, ...]
def cart_total():
    return sum([item["price"] * item["qty"] for item in st.session_state.cart])


def cart_count():
    return sum([item["qty"] for item in st.session_state.cart])


def qty_in_cart(name):
    return sum([item["qty"] for item in st.session_state.cart if item["name"] == name])


def find_in_cart(name):
    """The cart line of this dish, or None if the dish is not in the cart."""
    for item in st.session_state.cart:
        if item["name"] == name:
            return item
    return None


def add_to_cart(dish, qty=1):
    item = find_in_cart(dish.name)
    if item:
        item["qty"] += qty  # already in the cart: just add to the quantity
    else:
        st.session_state.cart.append({"name": dish.name, "price": dish.price, "qty": qty})
    st.session_state.last_added = dish.name  # the dish card says "Added!" once
    st.session_state.pending_dish = None


def add_or_ask(dish, qty=1):
    """Add the dish, or first ask who is ordering (a small form opens in the dish card)."""
    if st.session_state.customer:
        add_to_cart(dish, qty)
    else:
        st.session_state.pending_dish = dish.name


def change_qty(name, change):
    find_in_cart(name)["qty"] += change
    # a quantity of 0 removes the dish
    st.session_state.cart = [item for item in st.session_state.cart if item["qty"] > 0]


def remove_from_cart(name):
    st.session_state.cart = [item for item in st.session_state.cart if item["name"] != name]


# ---------- Showing things ----------
def dish_card(dish, page):
    """One dish: emoji, name, price, ingredient badges, quantity and an Add button.
    `page` keeps the widget keys different when the same dish is on two pages."""
    with st.container(border=True):
        st.markdown(f"**{dish.emoji()} {dish.name}** — {dish.price_text()}")
        if dish.description:
            st.caption(dish.description)
        if dish.tags:
            st.markdown(dish.badges())

        qty_col, btn_col = st.columns(2, vertical_alignment="bottom")
        qty = qty_col.number_input("Qty", 1, 10, 1, key=f"{page}_qty_{dish.name}")
        btn_col.button("➕ Add", key=f"{page}_add_{dish.name}", on_click=add_or_ask, args=(dish, qty))

        in_cart = qty_in_cart(dish.name)
        if st.session_state.last_added == dish.name:
            st.success(f"Added! You have {in_cart}× {dish.name} in your order ✅")
            st.session_state.last_added = None
        elif in_cart:
            st.caption(f"🛒 {in_cart} in your order")

        # The customer clicked "Add" before signing in: ask who is ordering, then add the dish
        if st.session_state.pending_dish == dish.name and st.session_state.customer is None:
            sign_in_form(f"{page}_signin", then=add_to_cart, args=(dish, qty))


def order_progress(status):
    """'🧾 New ━━ 👨‍🍳 Preparing ━━ 🛵 Delivered', with the steps already done in green."""
    position = STATUSES.index(status)
    steps = []
    for i, step in enumerate(STATUSES):
        label = f"{STATUS_EMOJI[step]} {step}"
        if i <= position:
            steps.append(f":green[**{label}**]")
        else:
            steps.append(f":gray[{label}]")
    return " ━━ ".join(steps)
