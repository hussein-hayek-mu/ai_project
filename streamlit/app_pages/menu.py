# Page "Menu & Order" (customers): filter the menu on the left,
# the customer's order on the right, then send it to the kitchen.
import streamlit as st
from menu_data import MENU, CATEGORIES, TAG_LABELS, PICKUP, delivery_fee, money
from store import add_order
from customer import (sign_in_form, dish_card, cart_total, cart_count,
                      change_qty, remove_from_cart)


def matches_filters(dish, search, categories, avoid, max_price):
    """True if the dish passes all the filters chosen by the customer."""
    text = (dish.name + " " + dish.description + " " + dish.section).lower()
    if search.lower() not in text:
        return False  # the search looks in the name, the description and the section
    if not search and categories and dish.category not in categories:
        return False  # wrong category (but a search looks in every category)
    if any([TAG_LABELS.get(tag, tag) in avoid for tag in dish.tags]):
        return False  # has an ingredient the customer wants to avoid
    return dish.price <= max_price


def place_order():
    # Send the order to the shared store so the kitchen can see it
    items_total = cart_total()
    fee = delivery_fee(st.session_state.zone, items_total)
    order_id = add_order(st.session_state.cart, st.session_state.zone, fee, st.session_state.notes, "Menu")
    st.session_state.cart = []
    st.session_state.notes = ""
    st.session_state.just_ordered = order_id


def clear_order():
    st.session_state.cart = []


# ---------- Page ----------
st.title("🍽️ Menu & Order")

# Celebrate right after an order is placed
if st.session_state.just_ordered:
    st.success(f"✅ Order #{st.session_state.just_ordered} was sent to the kitchen! "
               "Follow its status on the Home page.")
    st.balloons()
    st.session_state.just_ordered = None

# ---------- Filters ----------
with st.container(border=True):
    col1, col2, col3 = st.columns(3)
    search = col1.text_input("🔍 Search a dish", placeholder="e.g. pizza, poulet, café")
    categories = col2.multiselect("Category", CATEGORIES, default=CATEGORIES[:1])
    avoid = col3.multiselect("Avoid ingredients", list(TAG_LABELS.values()))

    col1, col2 = st.columns(2, vertical_alignment="bottom")
    highest = max([dish.price for dish in MENU])
    max_price = col1.slider("Max price (F CFA)", 1000, highest, highest, step=500)
    cheapest_first = col2.checkbox("💲 Cheapest first")

# Keep only the dishes that match all the filters
dishes = [dish for dish in MENU if matches_filters(dish, search, categories, avoid, max_price)]
if cheapest_first:
    dishes.sort(key=lambda d: d.price)

menu_col, order_col = st.columns(2)

# ---------- Menu ----------
with menu_col:
    st.subheader(f"Menu ({len(dishes)} dishes)")
    if not dishes:
        st.warning("No dish matches your filters.")
    for dish in dishes:
        dish_card(dish, "menu")

# ---------- Current order ----------
with order_col:
    with st.container(border=True):
        st.subheader(f"🧾 My order ({cart_count()} items)")

        if not st.session_state.cart:
            st.info("Your order is empty. Add dishes from the menu.")
        else:
            for item in st.session_state.cart:
                info, minus_col, plus_col, del_col = st.columns(4, vertical_alignment="center")
                info.markdown(f"**{item['qty']}× {item['name']}**  \n{money(item['price'] * item['qty'])}")
                minus_col.button("➖", key=f"minus_{item['name']}", on_click=change_qty,
                                 args=(item["name"], -1), width="stretch")
                plus_col.button("➕", key=f"plus_{item['name']}", on_click=change_qty,
                                args=(item["name"], 1), width="stretch")
                del_col.button("🗑️", key=f"del_{item['name']}", on_click=remove_from_cart,
                               args=(item["name"],), width="stretch")

            st.markdown("---")
            items_total = cart_total()
            fee = delivery_fee(st.session_state.zone, items_total)
            col1, col2 = st.columns(2)
            col1.metric("Dishes", money(items_total))
            if st.session_state.zone == PICKUP:
                col2.metric("Pickup", "Free")
            else:
                col2.metric(f"Delivery · {st.session_state.zone}", money(fee))
            st.metric("Total (cash only)", money(items_total + fee))
            st.caption("📍 Change the delivery zone in the sidebar.")

            st.text_area("Notes for the kitchen", key="notes", placeholder="e.g. no onions")
            if st.session_state.customer is None:
                sign_in_form("order")
            else:
                col1, col2 = st.columns(2)
                col1.button("✅ Place order", type="primary", on_click=place_order, width="stretch")
                col2.button("🗑️ Clear", on_click=clear_order, width="stretch")
