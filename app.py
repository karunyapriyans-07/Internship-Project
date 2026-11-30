from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    Response
)

from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db_connection, create_tables

from functools import wraps

from datetime import datetime, timedelta

import calendar
app = Flask(__name__)

app.secret_key = "shelflife_secret_key"

create_tables()

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            flash("Please login to continue.")

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper
@app.route("/")
def home():

    return render_template("home.html")

@app.route("/about")
def about():

    return render_template("about.html")
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if not name or not email or not password:

            flash("Please fill in all fields.")

            return redirect(url_for("register"))

        if password != confirm_password:

            flash("Passwords do not match.")

            return redirect(url_for("register"))

        connection = get_db_connection()

        existing_user = connection.execute(
            """
            SELECT id
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        if existing_user:

            connection.close()

            flash("Email already registered.")

            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        connection.execute(
            """
            INSERT INTO users
            (
                name,
                email,
                password
            )
            VALUES (?, ?, ?)
            """,
            (
                name,
                email,
                hashed_password
            )
        )

        connection.commit()
        connection.close()

        flash("Registration successful! Please login.")

        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        connection = get_db_connection()

        user = connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(
            user["password"],
            password
        ):

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]

            flash("Login successful!")

            return redirect(url_for("dashboard"))

        else:

            flash("Invalid email or password.")

    return render_template("login.html")

@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out.")

    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():

    user_id = session["user_id"]

    connection = get_db_connection()

    # Get all products
    items = connection.execute(
        """
        SELECT *
        FROM purchased_items
        WHERE user_id = ?
        ORDER BY purchase_date DESC
        """,
        (user_id,)
    ).fetchall()

    # Get category counts
    category_rows = connection.execute(
        """
        SELECT
            category,
            COUNT(*) AS count
        FROM purchased_items
        WHERE user_id = ?
        GROUP BY category
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    category_counts = {}

    for row in category_rows:

        category_counts[row["category"]] = row["count"]
    today = datetime.today().date()

    alerts = []

    for item in items:

        purchase_date = datetime.strptime(
            item["purchase_date"],
            "%Y-%m-%d"
        ).date()

        return_deadline = (
            purchase_date
            + timedelta(
                days=item["return_window_days"]
            )
        )

        return_days_left = (
            return_deadline - today
        ).days

        warranty_months = item["warranty_months"]

        warranty_year = (
            purchase_date.year
            +
            (
                (
                    purchase_date.month - 1
                    +
                    warranty_months
                ) // 12
            )
        )

        warranty_month = (
            (
                purchase_date.month - 1
                +
                warranty_months
            ) % 12
        ) + 1

        last_day = calendar.monthrange(
            warranty_year,
            warranty_month
        )[1]

        warranty_day = min(
            purchase_date.day,
            last_day
        )

        warranty_expiry = datetime(
            warranty_year,
            warranty_month,
            warranty_day
        ).date()

        warranty_days_left = (
            warranty_expiry - today
        ).days

        if return_days_left < 0:

            return_status = "Return window expired"

        elif return_days_left == 0:

            return_status = "Return window ends today"

        else:

            return_status = (
                f"Return window ends in "
                f"{return_days_left} days"
            )

        if warranty_days_left < 0:

            warranty_status = "Warranty expired"

        elif warranty_days_left == 0:

            warranty_status = "Warranty expires today"

        elif warranty_days_left <= 30:

            warranty_status = (
                f"Warranty expires in "
                f"{warranty_days_left} days"
            )

        else:

            warranty_status = "Warranty active"

        alerts.append({

            "item_id": item["id"],

            "product_name": item["product_name"],

            "return_status": return_status,

            "return_days_left": return_days_left,

            "warranty_status": warranty_status,

            "warranty_days_left": warranty_days_left

        })


    return render_template(
        "dashboard.html",
        items=items,
        category_counts=category_counts,
        alerts=alerts
    )

@app.route("/products")
@login_required
def products():

    user_id = session["user_id"]

    connection = get_db_connection()

    items = connection.execute(
        """
        SELECT *
        FROM purchased_items
        WHERE user_id = ?
        ORDER BY purchase_date DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "products.html",
        items=items
    )


@app.route("/add-item", methods=["GET", "POST"])
@login_required
def add_item():

    if request.method == "POST":

        product_name = request.form["product_name"]
        store_name = request.form["store_name"]
        category = request.form["category"]
        price = request.form["price"]
        purchase_date = request.form["purchase_date"]
        return_window_days = request.form["return_window_days"]
        warranty_months = request.form["warranty_months"]

        connection = get_db_connection()

        connection.execute(
            """
            INSERT INTO purchased_items
            (
                user_id,
                product_name,
                store_name,
                category,
                price,
                purchase_date,
                return_window_days,
                warranty_months
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                product_name,
                store_name,
                category,
                price,
                purchase_date,
                return_window_days,
                warranty_months
            )
        )

        connection.commit()
        connection.close()

        flash("Product added successfully!")

        return redirect(url_for("products"))

    return render_template("add_item.html")

@app.route("/edit-item/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit_item(item_id):

    user_id = session["user_id"]

    connection = get_db_connection()
    item = connection.execute(
        """
        SELECT *
        FROM purchased_items
        WHERE id = ?
        AND user_id = ?
        """,
        (
            item_id,
            user_id
        )
    ).fetchone()

    if item is None:

        connection.close()

        flash("Product not found.")

        return redirect(url_for("products"))


    # -----------------------------------------------------
    # UPDATE PRODUCT
    # -----------------------------------------------------

    if request.method == "POST":

        product_name = request.form["product_name"]
        store_name = request.form["store_name"]
        category = request.form["category"]
        price = request.form["price"]
        purchase_date = request.form["purchase_date"]
        return_window_days = request.form["return_window_days"]
        warranty_months = request.form["warranty_months"]

        connection.execute(
            """
            UPDATE purchased_items
            SET
                product_name = ?,
                store_name = ?,
                category = ?,
                price = ?,
                purchase_date = ?,
                return_window_days = ?,
                warranty_months = ?
            WHERE id = ?
            AND user_id = ?
            """,
            (
                product_name,
                store_name,
                category,
                price,
                purchase_date,
                return_window_days,
                warranty_months,
                item_id,
                user_id
            )
        )

        connection.commit()
        connection.close()

        flash("Product updated successfully!")

        return redirect(url_for("products"))


    connection.close()

    return render_template(
        "edit_item.html",
        item=item
    )


@app.route("/delete-item/<int:item_id>", methods=["POST"])
@login_required
def delete_item(item_id):

    user_id = session["user_id"]

    connection = get_db_connection()

    connection.execute(
        """
        DELETE FROM purchased_items
        WHERE id = ?
        AND user_id = ?
        """,
        (
            item_id,
            user_id
        )
    )

    connection.commit()
    connection.close()

    flash("Product deleted successfully.")

    return redirect(url_for("dashboard"))
@app.route("/returns")
@login_required
def returns():

    user_id = session["user_id"]

    connection = get_db_connection()

    items = connection.execute(
        """
        SELECT *
        FROM purchased_items
        WHERE user_id = ?
        ORDER BY purchase_date DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "returns.html",
        items=items
    )

@app.route("/warranty")
@login_required
def warranty():

    user_id = session["user_id"]

    connection = get_db_connection()

    items = connection.execute(
        """
        SELECT *
        FROM purchased_items
        WHERE user_id = ?
        ORDER BY purchase_date DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "warranty.html",
        items=items
    )
@app.route("/analytics")
@login_required
def analytics():

    user_id = session["user_id"]

    connection = get_db_connection()

    items = connection.execute(
        """
        SELECT *
        FROM purchased_items
        WHERE user_id = ?
        ORDER BY purchase_date DESC
        """,
        (user_id,)
    ).fetchall()

    category_rows = connection.execute(
        """
        SELECT
            category,
            COUNT(*) AS count
        FROM purchased_items
        WHERE user_id = ?
        GROUP BY category
        """,
        (user_id,)
    ).fetchall()

    category_counts = {}

    for row in category_rows:

        category_counts[row["category"]] = row["count"]

    spending_rows = connection.execute(
        """
        SELECT
            category,
            SUM(price) AS total
        FROM purchased_items
        WHERE user_id = ?
        GROUP BY category
        """,
        (user_id,)
    ).fetchall()

    category_spending = {}

    for row in spending_rows:

        category_spending[row["category"]] = row["total"]

    total_spending_row = connection.execute(
        """
        SELECT SUM(price) AS total
        FROM purchased_items
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    total_spending = (
        total_spending_row["total"]
        or 0
    )

    total_products = len(items)


    connection.close()


    return render_template(
        "analytics.html",
        items=items,
        category_counts=category_counts,
        category_spending=category_spending,
        total_spending=total_spending,
        total_products=total_products
    )

@app.route("/export-csv")
@login_required
def export_csv():

    user_id = session["user_id"]

    connection = get_db_connection()

    items = connection.execute(
        """
        SELECT
            product_name,
            store_name,
            category,
            price,
            purchase_date,
            return_window_days,
            warranty_months
        FROM purchased_items
        WHERE user_id = ?
        ORDER BY purchase_date DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()


    csv_data = (
        "Product Name,"
        "Store,"
        "Category,"
        "Price,"
        "Purchase Date,"
        "Return Window (Days),"
        "Warranty (Months)\n"
    )


    for item in items:

        csv_data += (
            f'"{item["product_name"]}",'
            f'"{item["store_name"]}",'
            f'"{item["category"]}",'
            f'"{item["price"]}",'
            f'"{item["purchase_date"]}",'
            f'"{item["return_window_days"]}",'
            f'"{item["warranty_months"]}"\n'
        )


    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                "attachment; filename=shelflife_products.csv"
        }
    )

@app.route("/settings")
@login_required
def settings():

    return render_template("settings.html")

@app.route("/profile")
@login_required
def profile():

    connection = get_db_connection()

    user = connection.execute(
        """
        SELECT
            id,
            name,
            email
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    connection.close()

    return render_template(
        "profile.html",
        user=user
    )

@app.route("/edit-profile", methods=["GET", "POST"])
@login_required
def edit_profile():

    connection = get_db_connection()

    user = connection.execute(
        """
        SELECT
            id,
            name,
            email
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        existing_user = connection.execute(
            """
            SELECT id
            FROM users
            WHERE email = ?
            AND id != ?
            """,
            (
                email,
                session["user_id"]
            )
        ).fetchone()


        if existing_user:

            connection.close()

            flash("That email is already being used.")

            return redirect(
                url_for("edit_profile")
            )

        connection.execute(
            """
            UPDATE users
            SET
                name = ?,
                email = ?
            WHERE id = ?
            """,
            (
                name,
                email,
                session["user_id"]
            )
        )

        connection.commit()
        connection.close()
        session["user_name"] = name
        session["user_email"] = email

        flash("Profile updated successfully.")

        return redirect(
            url_for("profile")
        )


    connection.close()

    return render_template(
        "edit_profile.html",
        user=user
    )

if __name__ == "__main__":

    app.run(debug=True)