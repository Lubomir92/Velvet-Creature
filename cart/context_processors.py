from products.models import Product


def cart_context(request):
    cart = request.session.get("cart", {})

    count = 0
    items = []
    total = 0

    for item_key, item_data in cart.items():
        # Extrahujeme skutočné ID produktu (napr. z "46_seda_open_frame" získame "46")
        try:
            real_product_id = int(str(item_key).split("_")[0])
        except (ValueError, IndexError):
            continue

        # Rozlíšime, či je item_data slovník s podrobnosťami alebo iba samotné číslo (množstvo)
        if isinstance(item_data, dict):
            qty = item_data.get("quantity", 0)
            color = item_data.get("color", "")
            finish = item_data.get("finish", "")
        else:
            qty = item_data
            color = ""
            finish = ""

        try:
            product = Product.objects.get(id=real_product_id)
            item_total = product.price * qty

            items.append({
                "product": product,
                "quantity": qty,
                "total_price": item_total,
                "item_key": item_key,
                "color": color,
                "finish": finish,
            })

            count += qty
            total += item_total

        except Product.DoesNotExist:
            continue

    return {
        "cart_count": count,
        "cart_items": items,
        "cart_total": total
    }