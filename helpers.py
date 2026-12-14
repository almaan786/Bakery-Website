import sqlite3

from werkzeug.security import generate_password_hash, check_password_hash

DATABASE = "bakery.db"


def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        )
     """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            price TEXT NOT NULL,
            price_unit TEXT NOT NULL DEFAULT 'piece',
            image TEXT,
            available INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (category_id)
            REFERENCES categories(id)
        )
    """)
 
    cursor.execute("PRAGMA table_info(products)")
    product_columns = [
        column["name"] for column in cursor.fetchall()
    ]

    if "featured" not in product_columns:
        cursor.execute("""
            ALTER TABLE products
            ADD COLUMN featured INTEGER NOT NULL DEFAULT 0
        """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price TEXT NOT NULL,
            delivery_method TEXT NOT NULL,
            address TEXT,
            note TEXT,
            ip_address TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (product_id)
            REFERENCES products(id)
        )
    """)
    connection.commit()
    connection.close()

##############################
## ORDER_HELPERS                          ##
##############################

def get_orders(status=None, search=None):

    connection = get_connection()
    cursor = connection.cursor()

    query = """
        SELECT
            orders.*,
            products.name AS product_name
        FROM orders

        JOIN products
            ON orders.product_id = products.id
    """

    conditions = []
    values = []

    if status:
        conditions.append("orders.status = ?")
        values.append(status)

    if search:
        conditions.append("""
            (
                orders.customer_name LIKE ?
                OR orders.phone LIKE ?
            )
        """)

        values.append("%" + search + "%")
        values.append("%" + search + "%")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY orders.id DESC"

    cursor.execute(query, values)

    orders = cursor.fetchall()

    connection.close()

    return orders

# Rate_limiting_helper 

def get_recent_order_count(ip_address):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM orders
        WHERE ip_address = ?
        AND created_at >= datetime('now', '-10 minutes')
    """, (ip_address,))

    order_count = cursor.fetchone()[0]

    connection.close()

    return order_count

# Admin Stats 

def get_total_products():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM products
    """)

    total_products = cursor.fetchone()[0]

    connection.close()

    return total_products

def get_total_orders():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM orders
    """)

    total_orders = cursor.fetchone()[0]

    connection.close()

    return total_orders

def get_pending_orders():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM orders
        WHERE status = ?
    """, ("Pending",))

    pending_orders = cursor.fetchone()[0]

    connection.close()

    return pending_orders

def get_recent_orders(limit=5):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            orders.*,
            products.name AS product_name
        FROM orders

        JOIN products
            ON orders.product_id = products.id

        ORDER BY orders.id DESC
        LIMIT ?
    """, (limit,))

    orders = cursor.fetchall()

    connection.close()

    return orders

def create_order(
    customer_name,
    phone,
    product_id,
    quantity,
    total_price,
    delivery_method,
    address,
    note,
    ip_address
    ):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO orders (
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
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
        customer_name,
        phone,
        product_id,
        quantity,
        total_price,
        delivery_method,
        address,
        note,
        ip_address
    ))

    connection.commit()
    connection.close()

def update_order_status(order_id, status):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE orders
        SET status = ?
        WHERE id = ?
    """, (
        status,
        order_id
    ))

    connection.commit()
    connection.close()


def get_products(category_id=None, search=None, sort="newest"):

    connection = get_connection()
    cursor = connection.cursor()

    query = """
        SELECT
            products.*,
            categories.name AS category_name
        FROM products
        JOIN categories
            ON products.category_id = categories.id
    """

    conditions = []
    values = []

    if category_id:
        conditions.append("products.category_id = ?")
        values.append(category_id)

    if search:
        conditions.append("products.name LIKE ?")
        values.append("%" + search + "%")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    if sort == "oldest":
        query += " ORDER BY products.id ASC"

    elif sort == "name_asc":
        query += " ORDER BY products.name ASC"

    elif sort == "name_desc":
        query += " ORDER BY products.name DESC"

    elif sort == "price_low":
        query += " ORDER BY products.price ASC"

    elif sort == "price_high":
        query += " ORDER BY products.price DESC"

    else:
        # Default = newest first
        query += " ORDER BY products.id DESC"

    cursor.execute(query, values)

    products = cursor.fetchall()

    connection.close()

    return products

def get_product_by_id(product_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM products
        WHERE id = ?
    """, (product_id,))

    product = cursor.fetchone()

    connection.close()

    return product

def create_product(
    name,
    category_id,
    description,
    price,
    price_unit,
    image,
    available
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO products (
            name,
            category_id,
            description,
            price,
            price_unit,
            image,
            available
        )
        VALUES (?, ?, ?, ?, ?, ?,?)
    """, (
        name,
        category_id,
        description,
        price,
        price_unit,
        image,
        available
    ))

    connection.commit()
    connection.close()

def update_product(
    product_id,
    name,
    category_id,
    description,
    price,
    price_unit,
    image,
    available
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE products
        SET
            name = ?,
            category_id = ?,
            description = ?,
            price = ?,
            price_unit = ?,
            image = ?,
            available = ?
        WHERE id = ?
    """, (
        name,
        category_id,
        description,
        price,
        price_unit,
        image,
        available,
        product_id
    ))

    connection.commit()
    connection.close()

def delete_product(product_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM products
        WHERE id = ?
    """, (product_id,))

    connection.commit()
    connection.close()

def get_categories():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            categories.id,
            categories.name,
            COUNT(products.id) AS product_count
        FROM categories

        LEFT JOIN products
            ON categories.id = products.category_id

        GROUP BY categories.id

        ORDER BY categories.name
    """)

    categories = cursor.fetchall()

    connection.close()

    return categories

def get_category_by_id(category_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM categories
        WHERE id = ?
    """, (category_id,))

    category = cursor.fetchone()

    connection.close()

    return category

def category_has_products(category_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM products
        WHERE category_id = ?
    """, (category_id,))

    product_count = cursor.fetchone()[0]

    connection.close()

    return product_count > 0

def create_category(name):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO categories (name)
        VALUES (?)
    """, (name,))

    connection.commit()

    connection.close()




def update_category(category_id, name):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        UPDATE categories
        SET name = ?
        WHERE id = ?
    """, (
        name,
        category_id
    ))

    connection.commit()

    connection.close()


def delete_category(category_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM categories
        WHERE id = ?
    """, (category_id,))

    connection.commit()

    connection.close()

def get_admin_by_username(username):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM admins
        WHERE username = ?
    """, (username,))

    admin = cursor.fetchone()

    connection.close()

    return admin

def create_admin(username, password):

    connection = get_connection()

    cursor = connection.cursor()

    password_hash = generate_password_hash(password)

    cursor.execute("""
        INSERT INTO admins (username, password_hash)
        VALUES (?, ?)
    """, (username, password_hash))

    connection.commit()
    connection.close()

##############################
## Custom Featured Products        ##
##############################

def get_featured_products():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            products.*,
            categories.name AS category_name
        FROM products
        JOIN categories
            ON products.category_id = categories.id
        WHERE products.featured = 1
        AND products.available = 1
        ORDER BY products.id DESC
    """)

    products = cursor.fetchall()
    connection.close()

    return products


def update_product_featured(product_id, featured):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE products
        SET featured = ?
        WHERE id = ?
    """, (featured, product_id))

    connection.commit()
    connection.close()
