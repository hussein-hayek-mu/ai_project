import streamlit as st
from menu_data import MENU, CATEGORIES

st.title("🍽️ Menu")
st.caption("This menu is read from the same documents the AI uses, so they always agree.")

# ---------- Filters ----------
col1, col2, col3 = st.columns([2, 2, 1])
search = col1.text_input("Search a dish", placeholder="e.g. pizza, poulet, nutella")
chosen = col2.multiselect("Categories", CATEGORIES, default=CATEGORIES)
max_price = col3.number_input("Max price (F CFA)", min_value=0, max_value=50000, value=20000, step=500)
sort_by = st.selectbox("Sort by", ["Category", "Price: low to high", "Price: high to low", "Name"])

dishes = [dish for dish in MENU
          if dish.category in chosen
          and dish.price <= max_price
          and search.lower() in (dish.name + " " + dish.description).lower()]

if sort_by == "Price: low to high":
    dishes.sort(key=lambda d: d.price)
elif sort_by == "Price: high to low":
    dishes.sort(key=lambda d: d.price, reverse=True)
elif sort_by == "Name":
    dishes.sort(key=lambda d: d.name)

st.write(f"**{len(dishes)} dishes found**")
if not dishes:
    st.info("No dish matches these filters.")

# ---------- One card per dish, 3 per row ----------
columns = st.columns(3)
for i, dish in enumerate(dishes):
    with columns[i % 3]:
        with st.container(border=True):
            st.markdown(f"**{dish.name}**")
            st.caption(f"{dish.category} › {dish.section}")
            if dish.description:
                st.write(dish.description)
            st.markdown(f"💲 **{dish.price_text()}**")
