from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse

from products.models import Product

ALLOWED_COLORS = [
    "ruzova",
    "cervena",
    "cierna",
    "seda",
    "biela",
    "zelena",
    "oranzova",
]

ALLOWED_FINISHES = [
    "with_background",
    "open_frame",
]


def _total_raw_quantity(cart):
    total = 0
    for val in cart.values():
        if isinstance(val, dict):
            total += int(val.get("quantity", 0))
        else:
            total += int(val)
    return total


def _resolve_cart_key(cart, key_or_product_id):
    """
    Podporuje presný item_key (napr. '12_ruzova_open_frame')
    aj staršie volanie podľa product_id (napr. '12').
    """
    key_str = str(key_or_product_id)
    if key_str in cart:
        return key_str

    for k, v in cart.items():
        if isinstance(v, dict) and str(v.get("product_id")) == key_str:
            return k

    return None


# ==================================================
# HELPER - BUILD CART DATA
# ==================================================

def get_cart_data(request):

    cart = request.session.get("cart", {})

    cart_items = []
    cart_total = 0
    cart_count = 0

    for item_key, item_data in cart.items():

        if isinstance(item_data, dict):
            product_id = item_data.get("product_id")
            quantity = int(item_data.get("quantity", 1))
            color = item_data.get("color", "")
            finish = item_data.get("finish", "")
        else:
            product_id = item_key
            quantity = int(item_data)
            color = ""
            finish = ""

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            continue

        item_total = product.price * quantity

        cart_items.append({
            "item_key": item_key,
            "product": product,
            "quantity": quantity,
            "color": color,
            "finish": finish,
            "total_price": item_total,
        })

        cart_total += item_total
        cart_count += quantity

    return {
        "cart_items": cart_items,
        "cart_total": cart_total,
        "cart_count": cart_count,
    }


# ==================================================
# ADD TO CART
# ==================================================

def add_to_cart(request, product_id):

    product = get_object_or_404(Product, id=product_id)
    cart = request.session.get("cart", {})
    product_id_str = str(product.id)

    color = (request.GET.get("color") or request.POST.get("color") or "").strip().lower()
    finish = (request.GET.get("finish") or request.POST.get("finish") or "").strip().lower()

    if color not in ALLOWED_COLORS:
        color = ""
    if finish not in ALLOWED_FINISHES:
        finish = ""

    if product.has_color_options:
        if not color:
            color = "ruzova"
        if not finish:
            finish = "with_background"
        item_key = f"{product_id_str}_{color}_{finish}"
    else:
        color = ""
        finish = ""
        item_key = product_id_str

    current_qty = 0
    if item_key in cart:
        current_qty = int(cart[item_key]["quantity"]) if isinstance(cart[item_key], dict) else int(cart[item_key])

    if product.stock <= 0 or current_qty + 1 > product.stock:
        return JsonResponse({
            "success": False,
            "message": f"Only {product.stock} pieces available",
            "cart_count": _total_raw_quantity(cart),
        })

    if item_key in cart:
        if isinstance(cart[item_key], dict):
            cart[item_key]["quantity"] = int(cart[item_key]["quantity"]) + 1
        else:
            cart[item_key] = int(cart[item_key]) + 1
    else:
        if color or finish:
            cart[item_key] = {
                "product_id": product_id_str,
                "quantity": 1,
                "color": color,
                "finish": finish,
            }
        else:
            cart[item_key] = 1

    request.session["cart"] = cart
    request.session.modified = True

    data = get_cart_data(request)

    return JsonResponse({
        "success": True,
        "cart_count": data["cart_count"],
        "cart_total": float(data["cart_total"]),
    })


# ==================================================
# CART DETAIL PAGE
# ==================================================

def cart_detail(request):

    data = get_cart_data(request)

    return render(
        request,
        "cart/cart_detail.html",
        data
    )


# ==================================================
# INCREASE QTY
# ==================================================

def increase_qty(request, product_id):

    cart = request.session.get("cart", {})
    resolved_key = _resolve_cart_key(cart, product_id)

    if resolved_key:
        entry = cart[resolved_key]
        if isinstance(entry, dict):
            product_id_val = entry.get("product_id")
            current_qty = int(entry.get("quantity", 1))
        else:
            product_id_val = resolved_key
            current_qty = int(entry)

        product = get_object_or_404(Product, id=product_id_val)

        if current_qty < product.stock:
            if isinstance(entry, dict):
                cart[resolved_key]["quantity"] = current_qty + 1
            else:
                cart[resolved_key] = current_qty + 1
        else:
            return JsonResponse({
                "success": False,
                "message": f"Only {product.stock} pieces available",
                "cart_count": _total_raw_quantity(cart),
            })

    request.session["cart"] = cart
    request.session.modified = True

    data = get_cart_data(request)

    return JsonResponse({
        "success": True,
        "cart_count": data["cart_count"],
        "cart_total": float(data["cart_total"]),
    })


# ==================================================
# DECREASE QTY
# ==================================================

def decrease_qty(request, product_id):

    cart = request.session.get("cart", {})
    resolved_key = _resolve_cart_key(cart, product_id)

    if resolved_key:
        entry = cart[resolved_key]
        if isinstance(entry, dict):
            new_qty = int(entry.get("quantity", 1)) - 1
            if new_qty <= 0:
                del cart[resolved_key]
            else:
                cart[resolved_key]["quantity"] = new_qty
        else:
            new_qty = int(entry) - 1
            if new_qty <= 0:
                del cart[resolved_key]
            else:
                cart[resolved_key] = new_qty

    request.session["cart"] = cart
    request.session.modified = True

    data = get_cart_data(request)

    return JsonResponse({
        "success": True,
        "cart_count": data["cart_count"],
        "cart_total": float(data["cart_total"]),
    })


# ==================================================
# REMOVE ITEM
# ==================================================

def remove_from_cart(request, product_id):

    cart = request.session.get("cart", {})
    resolved_key = _resolve_cart_key(cart, product_id)

    if resolved_key:
        del cart[resolved_key]

    request.session["cart"] = cart
    request.session.modified = True

    data = get_cart_data(request)

    return JsonResponse({
        "success": True,
        "cart_count": data["cart_count"],
        "cart_total": float(data["cart_total"]),
    })


# ==================================================
# CHECKOUT
# ==================================================

def checkout(request):

    data = get_cart_data(request)

    return render(
        request,
        "cart/checkout.html",
        data
    )


# ==================================================
# CART DRAWER HTML
# ==================================================

def cart_drawer(request):

    data = get_cart_data(request)

    return render(
        request,
        "cart/cart_drawer.html",
        data
    )


# ==================================================
# CONTEXT PROCESSOR
# ==================================================

def cart_context(request):

    return get_cart_data(request)