import streamlit as st
from datetime import datetime
from menu_data import (MENU, CATEGORIES, PHONE, PHONE_PREFIX, PHONE_DIGITS, ZONES,
                       format_price, delivery_fee, clean_phone, is_valid_phone)
from store import get_store

st.title("🍽️ Menu & Order")


def read_choices(dish):
    """
    Read the version, options and quantity the customer picked, from st.session_state.
    They are read AT THE MOMENT OF THE CLICK (not passed as button args): if the customer
    changes the quantity and clicks "Add" straight away, args would hold the old values.
    """
    key = dish["id"]
    state = st.session_state
    variant_label = state.get(f"variant_{key}", dish["variants"][0]["label"])
    chosen = []
    for i, group in enumerate(dish["options"]):
        labels = {option_label(c): c for c in group["choices"]}
        picked = state.get(f"opt_{key}_{i}")
        picked = picked if isinstance(picked, list) else [picked]
        chosen += [(labels[p]["name"], labels[p]["extra"]) for p in picked if p in labels]
    return variant_label, chosen, state.get(f"qty_{key}", 1)


def add_to_order(dish):
    """
    One order line per (dish + version + options): two Cheese Burgers in Combo
    are one line with qty 2, but a Combo and a simple Burger are two lines.
    """
    variant_label, chosen, qty = read_choices(dish)
    variant = next(v for v in dish["variants"] if v["label"] == variant_label)
    unit_price = variant["price"] + sum(extra for _, extra in chosen)

    name = dish["name"]
    if variant_label and len(dish["variants"]) > 1:
        name += f" ({variant_label})"
    if chosen:
        name += " – " + ", ".join(option for option, _ in chosen)

    for item in st.session_state.order:
        if item["name"] == name:
            item["qty"] += qty
            break
    else:
        st.session_state.order.append({"name": name, "price": unit_price, "qty": qty})
    st.toast(f"Added {qty}× {name}", icon="✅")


def order_problems():
    """What is still missing before the order can be placed (empty list = ready)."""
    state = st.session_state
    problems = []
    if not state.order:
        problems.append("add at least one dish")
    if len(state.get("customer_name", "").strip()) < 2:
        problems.append("enter your name")
    phone = state.get("customer_phone", "")
    if clean_phone(phone) in ("", PHONE_PREFIX):
        problems.append("enter your phone number")
    elif not is_valid_phone(phone):
        problems.append(f"the phone number must be {PHONE_PREFIX} followed by {PHONE_DIGITS} digits")
    if not state.get("customer_zone"):
        problems.append("choose your neighbourhood")
    if len(state.get("customer_address", "").strip()) < 3:
        problems.append("enter your address")
    return problems


def place_order():
    # Checked again at the moment of the click (the button is also disabled while something is missing)
    if order_problems():
        return
    state = st.session_state
    items_total = sum([item["price"] * item["qty"] for item in state.order])
    fee = delivery_fee(state.customer_zone, items_total)

    # Send the order to the shared store so the kitchen can see it
    orders = get_store()["orders"]
    order_id = len(orders) + 1
    orders.append({
        "id": order_id,
        "customer": {
            "name": state.customer_name.strip(),
            "phone": clean_phone(state.customer_phone),
            "zone": state.customer_zone,
            "address": state.customer_address.strip(),
        },
        "items": state.order,
        "notes": state.notes,
        "items_total": items_total,
        "delivery_fee": fee,
        "total": items_total + fee,
        "time": datetime.now().strftime("%H:%M"),
        "status": "New",
    })
    state.my_order_ids.append(order_id)   # so the Home page can show "your orders"
    state.order = []
    state.notes = ""
    state.just_ordered = True


def price_text(dish):
    if len(dish["variants"]) == 1:
        return format_price(dish["variants"][0]["price"])
    return " · ".join(f"{v['label']} {format_price(v['price'])}" for v in dish["variants"])


def option_label(choice):
    return choice["name"] + (f" (+{format_price(choice['extra'])})" if choice["extra"] else "")


def order_form(dish):
    """Version, options and quantity of one dish, inside a small pop-up."""
    key = dish["id"]
    if len(dish["variants"]) > 1:
        st.radio("Version", [v["label"] for v in dish["variants"]],
                                 format_func=lambda l: f"{l} – {format_price(next(v['price'] for v in dish['variants'] if v['label'] == l))}",
                                 key=f"variant_{key}")

    for i, group in enumerate(dish["options"]):
        labels = [option_label(c) for c in group["choices"]]
        title = f"{group['group_en']} ({group['group']})"
        if group["required"]:
            st.selectbox(f"{title} – required", labels, key=f"opt_{key}_{i}")
        elif group["max"] == 1:
            st.selectbox(f"{title} – optional", ["No, thanks"] + labels, key=f"opt_{key}_{i}")
        else:
            st.multiselect(f"{title} – optional, up to {group['max']}", labels,
                           max_selections=group["max"], key=f"opt_{key}_{i}")

    st.number_input("Quantity", 1, 10, 1, key=f"qty_{key}")
    st.button("Add to order", key=f"add_{key}", type="primary", on_click=add_to_order, args=(dish,))


# Celebrate right after an order is placed
if st.session_state.get("just_ordered"):
    st.session_state.just_ordered = False
    st.success("✅ Your order was sent to the kitchen! Follow its status on the Home page.")
    st.balloons()

# ---------- Filters ----------
max_menu_price = max(d["price"] for d in MENU)
with st.container(border=True):
    category = st.radio("Category", CATEGORIES, horizontal=True)
    col1, col2, col3 = st.columns(3)
    search = col1.text_input("🔍 Search a dish (searches the whole menu)")
    sections = sorted({d["section"] for d in MENU if d["tab_en"] == category})
    section = col2.selectbox("Section", ["All sections"] + sections, disabled=bool(search))
    max_price = col3.slider("Max price (F CFA)", 500, max_menu_price, max_menu_price, step=500)


def matches(dish):
    if search:  # a search looks in every category
        text = f"{dish['name']} {dish['aliases']} {dish['description']} {dish['section']}".lower()
        if search.lower() not in text:
            return False
    else:
        if dish["tab_en"] != category:
            return False
        if section != "All sections" and dish["section"] != section:
            return False
    return dish["price"] <= max_price


dishes = [dish for dish in MENU if matches(dish)]
menu_col, order_col = st.columns([2, 1])

# ---------- Menu ----------
with menu_col:
    st.subheader(f"{len(dishes)} dishes" + (f" matching “{search}”" if search else f" – {category}"))
    st.caption("Dish names and descriptions are written as on the restaurant's menu (in French). "
               "Ask the waiter 💬 if you want a translation or advice.")
    if not dishes:
        st.warning("No dish matches your filters.")

    current_section = None
    for dish in dishes:
        if dish["section"] != current_section:
            current_section = dish["section"]
            st.markdown(f"#### {current_section}")
        with st.container(border=True):
            info, action = st.columns([4, 1], vertical_alignment="center")
            with info:
                st.markdown(f"**{dish['name']}** — {price_text(dish)}")
                if dish["description"]:
                    st.caption(dish["description"])
                if dish["note"]:
                    st.caption(f"ℹ️ {dish['note']}")
                if dish["options"]:
                    st.caption("Choices: " + ", ".join(g["group_en"] for g in dish["options"]))
            with action:
                if dish["orderable"]:
                    with st.popover("➕ Add", use_container_width=True):
                        order_form(dish)
                else:
                    st.caption(f"Not available to order here — ask a staff member or call {PHONE}.")

# ---------- Current order ----------
with order_col:
    with st.container(border=True):
        st.subheader("🧾 Your order")

        if not st.session_state.order:
            st.info("Your order is empty.")
        else:
            st.dataframe(
                st.session_state.order, hide_index=True,
                column_config={
                    "name": "Dish",
                    "price": st.column_config.NumberColumn("Unit price (F CFA)", format="%d"),
                    "qty": "Qty",
                },
            )
            st.text_area("Notes for the kitchen", key="notes", placeholder="e.g. no onions")

            # ---------- Delivery details (all required) ----------
            st.markdown("**🛵 Delivery details**")
            st.text_input("Full name *", key="customer_name", placeholder="e.g. Awa Koné")
            st.text_input("Phone number *", key="customer_phone",
                          placeholder=f"{PHONE_PREFIX} 07 12 34 56 78",
                          help=f"{PHONE_PREFIX} followed by your {PHONE_DIGITS}-digit number")
            st.selectbox("Neighbourhood *", [z["name"] for z in ZONES], key="customer_zone",
                         index=None, placeholder="Choose your neighbourhood",
                         format_func=lambda n: f"{n} — delivery {format_price(next(z['fee'] for z in ZONES if z['name'] == n))}")
            st.text_input("Address *", key="customer_address",
                          placeholder="Street, building, landmark...")
            st.caption(f"Your neighbourhood is not in the list? Call us on {PHONE}.")

            # ---------- Totals ----------
            items_total = sum([item["price"] * item["qty"] for item in st.session_state.order])
            zone = st.session_state.get("customer_zone")
            fee = delivery_fee(zone, items_total) if zone else 0
            col1, col2 = st.columns(2)
            col1.metric("Items", format_price(items_total))
            col2.metric("Delivery", format_price(fee) if zone else "—")
            st.metric("Total to pay (cash)", format_price(items_total + fee))
            if zone and items_total >= 5000:
                st.caption("🎉 500 F CFA off the delivery: your items reach 5,000 F CFA.")

            # ---------- Place the order: only when nothing is missing ----------
            problems = order_problems()
            if problems:
                st.warning("To place your order: " + "; ".join(problems) + ".")
            col1, col2 = st.columns(2)
            col1.button("✅ Place order", type="primary", on_click=place_order, disabled=bool(problems))
            if col2.button("🗑️ Clear"):
                st.session_state.order = []
                st.rerun()
