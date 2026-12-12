from flask import Blueprint, jsonify, request

from routes.auth_routes import verify_token
from services.product_service import (
    create_products,
    get_all_products,
    get_product_by_id,
)
from services.product_service import delete_product as delete_product_service
from services.product_service import update_product as update_product_service
from decimal import Decimal, InvalidOperation


def register_product_routes(app, db, Product):
    product_bp = Blueprint("products", __name__)
    @product_bp.post("/products")
    def create_product():
                # Verify JWT
        payload, error, status = verify_token(app)

        if error:
            return error, status

        # Only admins can create products
        if payload.get("role") != "admin":
            return jsonify({
                "error": "Only admins can create products"
            }), 403
        
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "Request body is required"
            }), 400

        if "name" not in data:
            return jsonify({
                "error": "Name is required"
            }), 400

        if not isinstance(data["name"], str):
            return jsonify({
                "error": "Name must be a string"
            }), 400

        if not data["name"].strip():
            return jsonify({
                "error": "Name cannot be empty"
            }), 400

        if "price" not in data:
            return jsonify({
                "error": "Price is required"
            }), 400

        if not isinstance(data["price"], (int, float)):
            return jsonify({
                "error": "Price must be a number"
            }), 400

        if data["price"] <= 0:
            return jsonify({
                "error": "Price must be greater than 0"
            }), 400

        if "stock" not in data:
            return jsonify({
                "error": "Stock is required"
            }), 400

        if not isinstance(data["stock"], int):
            return jsonify({
                "error": "Stock must be an integer"
            }), 400

        if data["stock"] < 0:
            return jsonify({
                "error": "Stock cannot be negative"
            }), 400

        try:
          product = create_products(
          data["name"],
          data["price"],
          data["stock"]
          )
        except Exception:
         return jsonify({
        "error": "Failed to create product"
        }), 500

        return jsonify({
            "message": "Product created successfully",
            "product": {
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "stock": product.stock
            }
        }), 201

    @product_bp.get("/products")
    def get_products():

        # Validate page
        try:
            page = int(request.args.get("page", 1))
        except ValueError:
            return jsonify({
                "error": "Page must be an integer"
            }), 400

        if page < 1:
            return jsonify({
                "error": "Page must be at least 1"
            }), 400

        # Validate per_page
        try:
            per_page = int(request.args.get("per_page", 10))
        except ValueError:
            return jsonify({
                "error": "per_page must be an integer"
            }), 400

        if per_page < 1 or per_page > 100:
            return jsonify({
                "error": "per_page must be between 1 and 100"
            }), 400

        # Read search parameter
        search = request.args.get("search")

        if search is not None:
            search = search.strip()

            if len(search) > 100:
                return jsonify({
                    "error": "Search term cannot exceed 100 characters"
                }), 400

            if not search:
                search = None

        # Validate price filters
        try:
            min_price = (
                Decimal(request.args["min_price"])
                if "min_price" in request.args
                else None
            )

            max_price = (
                Decimal(request.args["max_price"])
                if "max_price" in request.args
                else None
            )

        except InvalidOperation:
            return jsonify({
                "error": "Price filters must be valid numbers"
            }), 400

        for price in (min_price, max_price):

            if price is not None and (
                not price.is_finite() or price < 0
            ):
                return jsonify({
                    "error": "Price filters must be non-negative finite numbers"
                }), 400

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            return jsonify({
                "error": "min_price cannot exceed max_price"
            }), 400

        # Validate sorting
        sort_by = request.args.get("sort_by", "id").lower()
        sort_order = request.args.get(
            "sort_order", "asc"
        ).lower()

        allowed_sort_fields = [
            "id",
            "name",
            "price",
            "stock"
        ]

        if sort_by not in allowed_sort_fields:
            return jsonify({
                "error": "Invalid sort field"
            }), 400

        if sort_order not in ("asc", "desc"):
            return jsonify({
                "error": "sort_order must be asc or desc"
            }), 400

        # Fetch filtered and paginated products
        total, products = get_all_products(
            page=page,
            per_page=per_page,
            search=search,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
            sort_order=sort_order
        )

        total_pages = (total + per_page - 1) // per_page

        # Return response
        return jsonify({
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
            "products": [
                {
                    "id": product.id,
                    "name": product.name,
                    "price": product.price,
                    "stock": product.stock
                }
                for product in products
            ]
        }), 200

    @product_bp.get("/products/<int:product_id>")
    def get_product(product_id):
        product = get_product_by_id(product_id)
        
        if not product:
            return jsonify({
                "error": "Product not found"
            }), 404

        return jsonify({
            "product": {
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "stock": product.stock
            }
        }), 200

    @product_bp.patch("/products/<int:product_id>")
    def update_product(product_id):
        payload, error, status = verify_token(app)

        if error:
            return error, status

        if payload.get("role") != "admin":
            return jsonify({
                "error": "Only admins can modify products"
            }), 403
        
        product = get_product_by_id(product_id)

        if not product:
            return jsonify({
                "error": "Product not found"
            }), 404

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "Request body is required"
            }), 400

        if "name" in data:
            if not isinstance(data["name"], str):
                return jsonify({
                    "error": "Name must be a string"
                }), 400

            product.name = data["name"].strip()

        if "price" in data:
            if not isinstance(data["price"], (int, float)):
                return jsonify({
                    "error": "Price must be a number"
                }), 400

            product.price = data["price"]

        if "stock" in data:
            if not isinstance(data["stock"], int):
                return jsonify({
                    "error": "Stock must be an integer"
                }), 400

            product.stock = data["stock"]

        try:
          product = update_product_service(product,data)

        except Exception:
            import traceback
            traceback.print_exc()

            return jsonify({
                "error": "Failed to update product"
            }), 500
        
        return jsonify({
         "message": "Product updated successfully",
         "product": {
        "id": product.id,
        "name": product.name,
        "price": product.price,
        "stock": product.stock
          }}), 200

    @product_bp.delete("/products/<int:product_id>")
    def delete_products(product_id):
        payload, error, status = verify_token(app)

        if error:
            return error, status

        if payload.get("role") != "admin":
            return jsonify({
                "error": "Only admins can delete products"
            }), 403
        
        
        product = get_product_by_id(product_id)

        if not product:
            return jsonify({
                "error": "Product not found"
            }), 404

        try:
         deleted = delete_product_service(product)
    
        except Exception:
         return jsonify({
         "error": "Failed to delete product"
          }), 500
        
        if not deleted:
          return jsonify({
           "error": "Cannot delete a product referenced by existing orders"
           }), 409

        return jsonify({
            "message": "Product deleted successfully"
        }), 200
    
    app.register_blueprint(product_bp)