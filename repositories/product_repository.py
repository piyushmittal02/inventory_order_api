from extensions import db
from models.orderitem import OrderItem
from models.product import Product


def save_product(product):
    try:
        db.session.add(product)
        db.session.commit()
        return product

    except Exception:
        db.session.rollback()
        raise


def find_all_products(
    page,
    per_page,
    search=None,
    min_price=None,
    max_price=None,
    sort_by="id",
    sort_order="asc"
):

    # Start with the product query
    query = Product.query

    # Filter by product name
    if search:
        query = query.filter(
            Product.name.ilike(f"%{search}%")
        )

    # Filter by minimum price
    if min_price is not None:
        query = query.filter(
            Product.price >= min_price
        )

    # Filter by maximum price
    if max_price is not None:
        query = query.filter(
            Product.price <= max_price
        )

    # Count matching products before pagination
    total = query.count()

    # Allowed sorting columns
    sort_columns = {
        "id": Product.id,
        "name": Product.name,
        "price": Product.price,
        "stock": Product.stock
    }

    sort_column = sort_columns[sort_by]

    # Determine sorting direction
    sort_expression = (
        sort_column.desc()
        if sort_order == "desc"
        else sort_column.asc()
    )

    # Use product ID as a secondary sorting key
    sort_expressions = [sort_expression]

    if sort_by != "id":
        sort_expressions.append(Product.id.asc())

    # Apply pagination
    products = (
        query
        .order_by(*sort_expressions)
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    return total, products


def find_product_by_id(product_id):
    return db.session.get(Product, product_id)


def save_product_changes(product):
    try:
        db.session.commit()
        return product

    except Exception:
        db.session.rollback()
        raise


def remove_product(product):
    try:
        db.session.delete(product)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise


def product_has_order_items(product_id):
    return (
        db.session.query(OrderItem.id)
        .filter_by(product_id=product_id)
        .first()
        is not None
    )