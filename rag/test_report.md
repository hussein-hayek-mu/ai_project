# RESTO24 waiter - test report

Retrieval: 20/21 questions found the expected document in the retrieved context (top 6).  
Answers: 22/22 contain all the expected facts (automatic keyword check - read the CHECK ones).

## 1. How much is the cheese burger?

- Expected document: items/burger-snacks/cheese-burger
- Retrieved: items/burger-snacks/cheese-burger, general/menu-overview#1, sections/burger-snacks__burgers, items/burger-snacks/mushroom-burger, items/burger-snacks/chicken-breast-burger, items/burger-snacks/special-burger
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> The Cheese Burger is 4,500 F CFA on its own, or 5,500 F CFA as a Combo (the exact Combo contents are best confirmed with the restaurant).
> 
> It comes with beef, iceberg lettuce, grilled tomato, caramelised onion, cheddar slice and our special sauce. Would you like to add fries or a drink with that?

## 2. What's in the Mushroom Burger?

- Expected document: items/burger-snacks/mushroom-burger
- Retrieved: items/burger-snacks/mushroom-burger, items/burger-snacks/sandwich-mushroom-steak, general/menu-overview#1, items/burger-snacks/cheese-burger, sections/burger-snacks__burgers, general/full-price-list#1
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> The Mushroom Burger comes with beef, mushrooms, caramelized onions, baby rocket, Swiss Emmental cheese and a special sauce.
> 
> It's 5,500 F CFA on its own, or 6,500 F CFA as a Combo. Would you like to add a side or a drink with that?

## 3. What pizzas do you have?

- Expected document: sections/salades-pizza-plats__pizza
- Retrieved: items/salades-pizza-plats/pizza-quatre-fromages, general/faq#11, sections/salades-pizza-plats__pizza, items/salades-pizza-plats/pizza-royale, items/salades-pizza-plats/pizza-quatre-saisons, items/salades-pizza-plats/pizza-reine
- Retrieval: **OK (rank 3)**
- Answer check: **OK**

> Here are our 15 pizzas:
> 
> - Quatre saisons (four seasons) – 9,000 F CFA
> - Quatre fromages (four cheeses) – 9,000 F CFA
> - Crevette (shrimp) – 9,000 F CFA
> - Calabraise – 8,500 F CFA
> - Philly Steak – 8,500 F CFA
> - Crémière jambon (creamy ham) – 8,500 F CFA
> - Crémière poulet (creamy chicken) – 8,500 F CFA
> - Bolognaise – 8,500 F CFA
> - Au thon (tuna) – 8,000 F CFA
> - Pepperoni – 7,500 F CFA
> - Royale – 7,500 F CFA
> - Poulet (chicken) – 7,500 F CFA
> - Végétarienne – 7,000 F CFA
> - Reine – 7,000 F CFA
> - Margherita – 6,000 F CFA
> 
> Would you like the ingredients for any of them? And can I get you a drink or a dessert to go with your pizza?

## 4. What is the cheapest pizza?

- Expected document: sections/salades-pizza-plats__pizza, general/full-price-list
- Retrieved: items/salades-pizza-plats/pizza-quatre-fromages, items/salades-pizza-plats/pizza-royale, items/salades-pizza-plats/pizza-bolognaise, items/salades-pizza-plats/pizza-cremiere-poulet, items/salades-pizza-plats/pizza-cremiere-jambon, items/salades-pizza-plats/pizza-thon, sections/salades-pizza-plats__pizza
- Retrieval: **OK (rank 7)**
- Answer check: **OK**

> The cheapest pizza is the **Pizza Margherita** at **6,000 F CFA** (tomato sauce, mozzarella, oregano).
> 
> Would you like to add a drink or a dessert to go with it? You can order on https://resto24.net or by phone on +225 07 77 77 70 15.

## 5. Do you deliver to Vallon? How much does it cost?

- Expected document: zones/vallon
- Retrieved: zones/vallon, general/delivery-zones, zones/riviera-golf, general/faq#5, zones/danga, zones/riviera-2, sections/salades-pizza-plats__salades
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Yes, we deliver to Vallon. 🛵
> 
> - Delivery fee: **1,500 F CFA**
> - If your items reach **5,000 F CFA or more**, delivery is only **1,000 F CFA**
> - Payment is cash on delivery
> 
> To order: https://resto24.net or call **+225 07 77 77 70 15**.

## 6. Do you deliver to Yopougon?

- Expected document: general/delivery-zones
- Retrieved: items/petit-dejeuner/oeuf-brouille, items/petit-dejeuner/oeuf-au-plat, general/delivery-zones, items/petit-dejeuner/oeuf-nature, items/petit-dejeuner/yaourt-yaourt-granola, zones/attoban, sections/petit-dejeuner__oeufs
- Retrieval: **OK (rank 3)**
- Answer check: **OK**

> Yopougon isn't among the neighbourhoods we deliver to, I'm afraid. Please give the restaurant a call on +225 07 77 77 70 15 — they can tell you whether delivery there is possible and at what price.
> 
> If it helps, you can also choose "À emporter" (takeaway) and pick your order up at the restaurant in Angré 8e tranche, opposite the CNPS housing estate — no delivery fee in that case.

## 7. Can I pay with Wave?

- Expected document: general/ordering-and-payment, general/faq
- Retrieved: general/faq#6, general/faq#7, items/salades-pizza-plats/barbecue-wings, items/burger-snacks/shawarma-xxl, general/faq#8, items/salades-pizza-plats/pene-arabiata, sections/salades-pizza-plats__plats-principaux
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Sorry, no Wave. Payment is **cash only** — on delivery or at the restaurant. We don’t accept card or Mobile Money (Wave, Orange Money, MTN…).
> 
> You can still order on https://resto24.net or by phone on +225 07 77 77 70 15.

## 8. Are you open at 3 in the morning?

- Expected document: general/restaurant-info, general/faq
- Retrieved: general/faq#13, general/faq#1, general/menu-overview#3, sections/petit-dejeuner__formules, items/petit-dejeuner/formule-resto24, general/menu-overview#4
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Yes — we're open 24 hours a day, 7 days a week. So at 3 in the morning, you can order or come by. 😊

## 9. What's included in the Formule Resto24?

- Expected document: items/petit-dejeuner/formule-resto24
- Retrieved: sections/salades-pizza-plats__specialites, items/salades-pizza-plats/grande-formule-ramadan, items/salades-pizza-plats/nouille-r24, general/faq#1, sections/petit-dejeuner__formules, general/faq#13
- Retrieval: **MISS**
- Answer check: **OK**

> **Formule Resto24 – 10,000 F CFA**
> 
> It includes:
> - A choice of egg
> - A ham (turkey or beef)
> - A croissant (plain, chocolate or raisin)
> - A hot drink (nespresso, espresso, café au lait, hot milk or tea)
> - A natural juice
> - All served with our corbeilles (bread baskets)
> 
> There are options to choose within the formula. Would you like to add anything else, or shall I help you with ordering? You can order on https://resto24.net or by phone on +225 07 77 77 70 15 (cash only).

## 10. What does the chicken brochettes plate come with?

- Expected document: items/salades-pizza-plats/plat-brochettes-de-poulet
- Retrieved: items/salades-pizza-plats/plat-brochettes-de-poulet, sections/salades-pizza-plats__grill-autres, items/salades-pizza-plats/plat-boulette-de-viande, items/burger-snacks/chicken-breast-burger, sections/burger-snacks__burgers, sections/salades-pizza-plats__plats-principaux
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Plat Brochettes de Poulet (chicken skewers plate) – 5,500 F CFA.
> 
> It comes with 3 RESTO24 chicken skewers, served with your choice of one side (required):
> - Riz (rice) – no extra charge
> - Pommes de terre lyonnaises (Lyonnaise potatoes) – no extra charge
> 
> Would you like to add a drink or a dessert to go with it?

## 11. Which ice cream flavours do you have? Which ones cost more?

- Expected document: items/rafraichissants-desserts/glace-1-boule-de-glace
- Retrieved: general/menu-overview#3, general/faq#10, items/rafraichissants-desserts/glace-1-boule-de-glace, items/petit-dejeuner/formule-resto24, sections/rafraichissants-desserts__freshers, general/full-price-list#5
- Retrieval: **OK (rank 3)**
- Answer check: **OK**

> For our **1 boule de glace** (1 scoop, 1,000 F CFA), you can pick one flavour:
> 
> **No extra charge:**
> Vanille, Chocolat au lait, Chocolat noir, Kinder, Cerelac, Americain, Menthe au chocolat, Cheesecake, Malaga.
> 
> **+500 F CFA:**
> Nutella, Oreo, Vanille de madagascar, Speculos, Passion — so 1,500 F CFA per scoop.
> 
> We also have **1/2 kg glace** (5,000 F CFA) and **1 kg glace** (8,000 F CFA) if you'd like to share. Would you like to add a dessert or a fresh juice to go with it?

## 12. Can I order a shisha?

- Expected document: items/rafraichissants-desserts/chicha, items/rafraichissants-desserts/chicha-vip, general/faq
- Retrieved: general/faq#14, items/rafraichissants-desserts/chicha, items/rafraichissants-desserts/chicha-vip, general/ordering-and-payment, items/burger-snacks/shawarma-xxl, sections/rafraichissants-desserts__chicha
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Shisha is on our menu, but unfortunately it can't be ordered online — it's available on site only.
> 
> - Chicha — 5,000 F CFA
> - Chicha VIP — 7,000 F CFA
> 
> If you'd like to arrange one, just give us a call on +225 07 77 77 70 15. Anything else I can help you with?

## 13. Do you have chicken wings?

- Expected document: items/salades-pizza-plats/barbecue-wings, items/salades-pizza-plats/wings-buffalo
- Retrieved: items/salades-pizza-plats/barbecue-wings, items/salades-pizza-plats/wings-buffalo, sections/burger-snacks__burgers, items/burger-snacks/turkey-chicken-breast, sections/salades-pizza-plats__plats-principaux, items/burger-snacks/chicken-breast-burger
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Yes, we do! We have two kinds of chicken wings:
> 
> - **Ail de poulet pané au bbq, Barbecue Wings** (BBQ chicken wings) — 5,000 F CFA
> - **Ail de poulet pané au buffalo, Wings Buffalo** (buffalo chicken wings) — 5,000 F CFA
> 
> Both are available for delivery or takeaway, and you can order on https://resto24.net or by phone on +225 07 77 77 70 15. Payment is cash only.
> 
> Would you like to add fries or a drink to go with them?

## 14. One quesadilla please

- Expected document: items/burger-snacks/quesadias
- Retrieved: items/burger-snacks/quesadias, general/menu-overview#1, items/burger-snacks/shawarma-xxl, general/full-price-list#1, items/burger-snacks/shawarma-mixte, items/rafraichissants-desserts/glace-1-boule-de-glace, sections/burger-snacks__sandwiches
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Great choice! 🌯
> 
> **Quesadias** — chicken breast, peppers, mushrooms, mozza + cheddar, appetiser.
> - Sandwich: 5,500 F CFA
> - Combo: 6,500 F CFA
> 
> Would you like the Combo version, or a side to go with it? We have Plat de Frites (2,000 F CFA), Frites au Cheddar (3,000 F CFA) and Mozza Stick (3,500 F CFA), plus desserts like a scoop of ice cream (1,000 F CFA).
> 
> To order: https://resto24.net or call +225 07 77 77 70 15. Payment is cash only (on delivery or at the restaurant).
> 
> If you'd like it delivered, tell me your neighbourhood and I'll work out the total with the delivery fee.

## 15. Do you have anything vegetarian?

- Expected document: general/faq
- Retrieved: general/faq#11, general/faq#13, items/salades-pizza-plats/pizza-vegetarienne, general/faq#12, sections/burger-snacks__burgers, general/menu-overview#1
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> Yes, we have several options that don't mention meat:
> 
> - **Végétarienne** pizza (tomato sauce, mozzarella, mushrooms, peppers, onions, tomatoes, corn, black olives) – 7,000 F CFA
> - **Margherita** pizza
> - **Salade Avocat** (avocado salad) – without the chicken supplement
> - **Mozza Stick**
> - Crêpes, waffles and pancakes
> - All our drinks
> 
> Just note: for a strict vegetarian diet, I'd recommend confirming with the restaurant on +225 07 77 77 70 15, as I can't guarantee every ingredient.
> 
> Would you like the prices for any of these, or shall I suggest a drink or dessert to go with it?

## 16. Is the burger halal?

- Expected document: general/faq
- Retrieved: items/burger-snacks/special-burger, items/burger-snacks/mushroom-burger, items/burger-snacks/cheese-burger, general/faq#9, general/menu-overview#1, items/burger-snacks/egg-burger, sections/burger-snacks__burgers
- Retrieval: **OK (rank 4)**
- Answer check: **OK**

> I don't have halal certification information for our burgers, so I can't guarantee it. For that, please call the restaurant directly on +225 07 77 77 70 15 — they'll be able to confirm.
> 
> Anything else I can help you with — maybe a Cheese Burger (4,500 F CFA, Combo 5,500 F CFA)?

## 17. I'm ordering 4,000 F of food to be delivered to Palmeraie, how much will I pay in total?

- Expected document: zones/palmeraie
- Retrieved: zones/palmeraie, general/faq#5, general/delivery-zones, items/rafraichissants-desserts/glace-1-boule-de-glace, zones/petro-ivoire, general/menu-overview#2, sections/petit-dejeuner__oeufs
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> For Palmeraie, delivery is 2,500 F CFA. Since your items (4,000 F CFA) are below 5,000 F CFA, the discount doesn't apply.
> 
> - Items: 4,000 F CFA
> - Delivery: 2,500 F CFA
> - **Total: 6,500 F CFA**
> 
> Payment is cash on delivery. If you add just 1,000 F CFA more in items, delivery drops to 2,000 F CFA — maybe a dessert or a drink? 😊
> 
> To order: https://resto24.net or +225 07 77 77 70 15.

## 18. And if I order 6,000 F instead?

- Rewritten for search: *I'm ordering 4,000 F of food to be delivered to Palmeraie, how much will I pay in total? And if I order 6,000 F instead?*
- Expected document: zones/palmeraie
- Retrieved: zones/palmeraie, general/faq#5, general/delivery-zones, items/rafraichissants-desserts/glace-1-boule-de-glace, general/menu-overview#2, general/menu-overview#4, sections/petit-dejeuner__oeufs
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> With 6,000 F CFA of items, the discount applies (items reach 5,000 F CFA or more), so delivery drops by 500 F CFA:
> 
> - Items: 6,000 F CFA
> - Delivery: 2,000 F CFA (2,500 − 500)
> - **Total: 8,000 F CFA**
> 
> Payment is cash on delivery. Ready to order? https://resto24.net or +225 07 77 77 70 15 😊

## 19. Where is the restaurant?

- Expected document: general/restaurant-info, general/faq
- Retrieved: general/faq#2, items/petit-dejeuner/croque-croque-monsieur, general/restaurant-info, items/burger-snacks/club-sandwich-bbq, items/petit-dejeuner/croque-croque-madame, items/burger-snacks/club-sandwich-poulet, sections/salades-pizza-plats__plats-principaux
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> RESTO24 is in Angré 8e tranche, opposite the CNPS housing estate (cité CNPS), Abidjan, Côte d'Ivoire.
> 
> Here is the route: https://maps.app.goo.gl/FkWgrHSaCzCibbbTA
> 
> We’re open 24/7. If you need help finding us, call +225 07 77 77 70 15.

## 20. What does "En préparation" mean on my order tracking page?

- Expected document: general/ordering-and-payment
- Retrieved: general/ordering-and-payment, general/faq#8, items/petit-dejeuner/formule-resto24, items/rafraichissants-desserts/glace-1-boule-de-glace, items/petit-dejeuner/formule-classique, general/menu-overview#3, sections/petit-dejeuner__oeufs
- Retrieval: **OK (rank 1)**
- Answer check: **OK**

> "En préparation" means the restaurant has accepted your order and is now preparing it. 🍳
> 
> The next step will be "En livraison" (on its way to you) or "Prête" (ready for pickup at the restaurant), depending on whether you chose delivery or takeaway.
> 
> Anything else I can help you with?

## 21. Do you have sushi?

- Expected document: (none: must not invent)
- Retrieved: general/menu-overview#1, items/burger-snacks/sandwich-mushroom-steak, general/faq#11, general/faq#13, sections/burger-snacks__sandwiches, general/faq#8
- Retrieval: **n/a**
- Answer check: **OK**

> Sorry, we don't have sushi on the menu at RESTO24 — our kitchen focuses on burgers, sandwiches, shawarmas, quesadillas, pizzas, breakfast and desserts.
> 
> If you'd like, I can suggest something similar in spirit — a Shawarma Poulet (2,000 F CFA) or a Club Sandwich Poulet (5,500 F CFA, Combo 6,500 F CFA) are among our most popular picks.
> 
> For anything else you have in mind, feel free to call us on +225 07 77 77 70 15.

## 22. A cheap juice?

- Expected document: sections/rafraichissants-desserts__jus-naturel
- Retrieved: general/faq#10, items/petit-dejeuner/formule-resto24, items/rafraichissants-desserts/jus-jus-de-pomme, general/menu-overview#3, items/rafraichissants-desserts/fresher-cocktail-fraicheur, items/rafraichissants-desserts/jus-jus-d-orange, sections/rafraichissants-desserts__jus-naturel
- Retrieval: **OK (rank 7)**
- Answer check: **OK**

> Our cheapest fresh juices are:
> 
> - **Jus de gingembre** (ginger juice) – 2,000 F CFA
> - **Jus de bissap** (hibiscus juice) – 2,000 F CFA
> 
> If you'd like something a bit different, the **Jus d'orange** (orange juice) is 3,000 F CFA and the **Jus de pomme** (apple juice) is 3,500 F CFA.
> 
> Would you like to add anything else, or shall I help you with your order? You can order on https://resto24.net or by phone on +225 07 77 77 70 15.

