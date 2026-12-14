from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import check_password_hash
from helpers import (
    init_db,
    get_admin_by_username,
    get_total_orders,
    get_pending_orders,
    get_recent_orders,
    get_recent_order_count,
    get_orders,
    create_order,
    update_order_status,
    get_total_products,
    get_products,
    get_product_by_id,
    create_product,
    update_product,
    delete_product,
    get_categories,
    get_category_by_id,
    create_category,
    update_category,
    delete_category,
    category_has_products,
    get_featured_products,
    update_product_featured,
)

app = Flask(__name__)

app.secret_key = "your-secret-key"

init_db()

@app.route("/")
def home():
    featured_products = get_featured_products()

    return render_template(
        "index.html",
        featured_products=featured_products
    )

@app.route("/products")
def products():
    category_id = request.args.get("category_id")

    products = get_products(
	category_id=category_id 
    )

    categories = get_categories()

    return render_template(
        "products.html",
        products=products,
        categories=categories
    )

@app.route("/order", methods=["GET", "POST"])
def order():
    
    products = get_products()
    if request.method == "POST":

        ip_address = request.remote_addr
        customer_name = request.form["customer_name"]
        phone = request.form["phone"]
        product_id = request.form["product_id"]
        quantity = request.form["quantity"]
        delivery_method = request.form["delivery_method"]
        address = request.form["address"]
        note = request.form["note"]

        if delivery_method == "Delivery" and not address.strip():

            return "Address is required for delivery.", 400

        if get_recent_order_count(ip_address) >= 3:

            return "Too many orders. Please try again later.", 429

        product = get_product_by_id(product_id)

        quantity = int(quantity)
     
        if not product:
            return "Product not found", 404

        if quantity <= 0:
            return "Quantity must be at least 1", 400

        total_price = float(product["price"]) * quantity
        
        create_order(
            customer_name,
            phone,
            product_id,
            quantity,
            total_price,
            delivery_method,
            address,
            note,
            ip_address
        )

        return "Order placed successfully!"

    return render_template(
                   "order.html",
                    products = products
    )

@app.route("/admin/orders")
def admin_orders():

    if "admin_id" not in session:
        return redirect("/admin/login")

    status = request.args.get("status")

    search = request.args.get("search")

    orders = get_orders(status,search)

    return render_template(
        "admin/admin_orders.html",
        orders=orders,
        selected_status=status,
        search=search
    )

@app.route("/admin/orders/status/<int:order_id>", methods=["POST"])
def update_order_status_route(order_id):

    if "admin_id" not in session:
        return redirect("/admin/login")

    status = request.form["status"]

    update_order_status(
        order_id,
        status
    )

    return redirect("/admin/orders")

@app.route("/admin/products/featured/<int:product_id>", methods=["POST"])
def toggle_product_featured(product_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    product = get_product_by_id(product_id)

    if product is None:
        return redirect(url_for("admin_products"))

    featured = 0 if product["featured"] else 1

    update_product_featured(product_id, featured)

    return redirect(url_for("admin_products"))

@app.route("/admin/products")
def admin_products():

    if "admin_id" not in session:
        return redirect("/admin/login")

    category_id = request.args.get("category_id")
    search = request.args.get("search")
    sort = request.args.get("sort", "newest")

    products = get_products(
        category_id=category_id,
        search=search,
        sort=sort
    )

    categories = get_categories()

    return render_template(
        "admin/admin_products.html",
        products=products,
        categories=categories
    )

@app.route("/admin/products/add", methods=["GET", "POST"])
def add_product():

    if "admin_id" not in session:
        return redirect("/admin/login")

    categories = get_categories()

    if request.method == "POST":

        name = request.form["name"]
        category_id = request.form["category_id"]
        description = request.form["description"]
        price = request.form["price"]
        price_unit = request.form["price_unit"]
        image = request.form["image"]
        available = 1 if "available" in request.form else 0

        create_product(
            name,
            category_id,
            description,
            price,
            price_unit,
            image,
            available
        )

        return redirect("/admin/products")

    return render_template(
        "admin/admin_product_form.html",
        categories=categories,
        product=None
    )

@app.route("/admin/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    if "admin_id" not in session:
        return redirect("/admin/login")

    product = get_product_by_id(product_id)

    if not product:
        return "Product not found", 404

    categories = get_categories()

    if request.method == "POST":

        name = request.form["name"]
        category_id = request.form["category_id"]
        description = request.form["description"]
        price = request.form["price"]
        price_unit = request.form["price_unit"]
        image = request.form["image"]
        available = 1 if "available" in request.form else 0

        update_product(
            product_id,
            name,
            category_id,
            description,
            price,
            price_unit,
            image,
            available
        )

        return redirect("/admin/products")

    return render_template(
        "admin/admin_product_form.html",
        product=product,
        categories=categories
    )

@app.route("/admin/products/delete/<int:product_id>", methods=["POST"])
def delete_product_route(product_id):

    if "admin_id" not in session:
        return redirect("/admin/login")

    delete_product(product_id)

    return redirect("/admin/products")

@app.route("/admin/categories")
def admin_categories():

    if "admin_id" not in session:
        return redirect("/admin/login")

    categories = get_categories()

    return render_template(
        "admin/admin_categories.html",
        categories=categories
    )

@app.route("/admin/categories/add", methods=["GET", "POST"])
def add_category():

    if "admin_id" not in session:
        return redirect("/admin/login")

    if request.method == "POST":

        name = request.form["name"]

        create_category(name)

        return redirect("/admin/categories")

    return render_template(
        "admin/admin_category_form.html",
        category=None
    )

@app.route("/admin/categories/edit/<int:category_id>", methods=["GET", "POST"])
def edit_category(category_id):

    if "admin_id" not in session:
        return redirect("/admin/login")


    category = get_category_by_id(category_id)


    if not category:
        return "Category not found", 404


    if request.method == "POST":

        name = request.form["name"]

        update_category(
            category_id,
            name
        )

        return redirect("/admin/categories")


    return render_template(
        "admin/admin_category_form.html",
        category=category
    )

@app.route("/admin/categories/delete/<int:category_id>", methods=["POST"])
def delete_category_route(category_id):

    if "admin_id" not in session:
        return redirect("/admin/login")

    if category_has_products(category_id):
        return "Cannot delete category because it contains products.", 400

    delete_category(category_id)

    return redirect("/admin/categories")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        admin = get_admin_by_username(username)

        if admin and check_password_hash(
            admin["password_hash"],
            password
        ):

            session["admin_id"] = admin["id"]

            return redirect("/admin")

    return render_template("admin/login.html")

@app.route("/admin/logout")
def admin_logout():

    session.pop("admin_id", None)

    return redirect("/admin/login")

@app.route("/admin")
def admin_dashboard():

    if "admin_id" not in session:
        return redirect("/admin/login")

    total_products = get_total_products()
    total_orders = get_total_orders()
    pending_orders = get_pending_orders()
    recent_orders = get_recent_orders()

    return render_template(
        "admin/dashboard.html",
        total_products=total_products,
        total_orders=total_orders,
        pending_orders=pending_orders,
        recent_orders=recent_orders
    )

if __name__ == "__main__":
    app.run(debug=True)	
