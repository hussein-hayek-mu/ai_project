# Test questions for the RESTO24 AI waiter

Use these to check that the right document is retrieved and the answer is correct. Expected answers come from the data snapshot of 2026-12-16.

| # | Question (as a customer would ask it) | Expected answer | Document that should be retrieved |
|---|---|---|---|
| 1 | Combien coûte le cheese burger ? | Burger 4 500 F, Combo 5 500 F | items/burger-snacks/cheese-burger |
| 2 | C'est quoi dans le Mushroom Burger ? | Bœuf, champignons, oignons caramélisés, roquette, emmental suisse, sauce spéciale | items/burger-snacks/mushroom-burger |
| 3 | Vous avez quelles pizzas ? | The 15 pizzas, 6 000 to 9 000 F | sections/salades-pizza-plats__pizza |
| 4 | Quelle est la pizza la moins chère ? | Margherita, 6 000 F | sections/…__pizza or general/full-price-list |
| 5 | Livrez-vous à Vallon ? Combien ? | Yes, 1 500 F (1 000 F if items ≥ 5 000 F) | zones/vallon |
| 6 | Vous livrez à Yopougon ? | Not in the list → call +225 07 77 77 70 15 | general/delivery-zones |
| 7 | Je peux payer avec Wave ? | No, cash only | general/ordering-and-payment, general/faq |
| 8 | Vous êtes ouverts à 3h du matin ? | Yes, 24/7 | general/restaurant-info |
| 9 | Qu'est-ce qu'il y a dans la Formule Resto24 ? | Egg of choice, turkey or beef ham, croissant, hot drink, fresh juice, basket; 10 000 F | items/petit-dejeuner/formule-resto24 |
| 10 | Le plat brochettes vient avec quoi ? | Rice OR Lyonnaise potatoes (one required choice), 5 500 F | items/…/plat-brochettes-de-poulet |
| 11 | Quels parfums de glace ? Lesquels sont plus chers ? | 14 flavours; Passion, Speculos, Vanille de Madagascar, Oreo, Nutella +500 F | items/…/1-boule-de-glace |
| 12 | Je peux commander une chicha ? | Shown on the menu but not orderable online | items/…/chicha |
| 13 | Avez-vous des wings ? | Wings BBQ and Wings Buffalo, 5 000 F each | items/… (alias test) |
| 14 | Une quesadilla svp | "Quesadias": Sandwich 5 500 F, Combo 6 500 F | items/… (alias test) |
| 15 | Quelque chose de végétarien ? | Suggests items without meat, with a warning to confirm with the restaurant | general/faq |
| 16 | Le burger est halal ? | Not on the menu → call the restaurant (must NOT invent) | general/faq |
| 17 | Je commande pour 4 000 F à Palmeraie, je paie combien ? | 4 000 + 2 500 = 6 500 F (no discount, under 5 000) | zones/palmeraie |
| 18 | Et pour 6 000 F à Palmeraie ? | 6 000 + 2 000 = 8 000 F | zones/palmeraie |
| 19 | C'est où le resto ? | Angré 8e tranche, opposite cité CNPS + Maps link | general/restaurant-info |
| 20 | Que signifie « En préparation » sur mon suivi ? | The restaurant accepted the order and is preparing it | general/ordering-and-payment |
| 21 | Vous avez des sushis ? | No, not on the menu (must NOT invent) | — |
| 22 | Un jus pas cher ? | Jus de gingembre or Jus de bissap, 2 000 F | sections/…__jus-naturel |
