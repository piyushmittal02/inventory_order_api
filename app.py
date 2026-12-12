
from flask import Flask
from flask_migrate import Migrate

from config import Config
from extensions import db

# Models
from models.product import Product
from models.user import User
from models.order import Order
from models.orderitem import OrderItem

# Route registration functions
from routes.auth_routes import register_auth
from routes.product_routes import register_product_routes
from routes.order_routes import register_order_routes


# Initialize Flask application
app = Flask(__name__)
app.config.from_object(Config)

# Initialize database and migrations
db.init_app(app)
migrate = Migrate(app, db)

# Register authentication routes
register_auth(app, db, User)

# Register product routes
register_product_routes(app, db, Product)

# Register order routes
register_order_routes(app)


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False
    )
