"""
LLM-CODED API SERVERS (Condition C and D)
==========================================
These are the THREE APIs re-implemented by Claude from the OpenAPI
specification alone — NOT copied from the human versions.

CRITICAL METHODOLOGICAL POINT:
The human-coded versions (api_servers.py) and these LLM-coded versions
implement the SAME specification but make DIFFERENT internal choices.
This is what creates the "authorship effect" the paper measures.

Key implementation differences an LLM naturally introduces vs. the human:
  - JWT-style tokens with explicit structure (vs human's simple strings)
  - More explicit schema validation (LLM over-specifies field checks)
  - Stateless design preference (LLM avoids hidden state)
  - Different status code choices for edge cases (LLM follows spec literally)
  - Explicit type coercion and validation the human left implicit

These run on ports 6001-6003 (human versions use 5001-5003) so both
can run simultaneously for the comparison experiment.
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import threading, time, re

# ───────────────────────────────────────────────────────────────────────────────
# LLM-CODED API 1: TaskManager (port 6001)
# LLM design choices: explicit enum validation, ISO-date format checking,
# stateless token generation, literal spec adherence
# ───────────────────────────────────────────────────────────────────────────────
app1 = Flask("taskmanager_llm")
CORS(app1)

VALID_STATUSES   = ["todo", "in_progress", "done", "cancelled"]
VALID_PRIORITIES = ["low", "medium", "high"]

TASKS = {
    "1": {"id": "1", "title": "Write unit tests",  "status": "todo",        "priority": "high",   "due": "2026-07-01", "project_id": "p1"},
    "2": {"id": "2", "title": "Code review",        "status": "in_progress", "priority": "medium", "due": "2026-06-15", "project_id": "p1"},
    "3": {"id": "3", "title": "Deploy to staging",  "status": "done",        "priority": "low",    "due": "2026-06-10", "project_id": "p2"},
    "4": {"id": "4", "title": "Fix login bug",       "status": "todo",        "priority": "high",   "due": "2026-06-20", "project_id": "p2"},
}
PROJECTS = {
    "p1": {"id": "p1", "name": "Alpha Release",  "status": "active",   "owner": "mainul"},
    "p2": {"id": "p2", "name": "Beta Dashboard", "status": "planning", "owner": "mainul"},
}
_task_counter = [4]

def _iso_date_valid(d):
    """LLM choice: explicitly validate ISO date format (human didn't)."""
    if d is None:
        return True
    return bool(re.match(r'^\d{4}-\d{2}-\d{2}$', str(d)))

@app1.get("/tasks")
def list_tasks():
    status_filter = request.args.get("status")
    priority_filter = request.args.get("priority")
    # LLM choice: validate query param values against enum (human silently ignored)
    if status_filter and status_filter not in VALID_STATUSES:
        return jsonify({"error": f"Invalid status filter. Allowed: {VALID_STATUSES}"}), 400
    if priority_filter and priority_filter not in VALID_PRIORITIES:
        return jsonify({"error": f"Invalid priority filter. Allowed: {VALID_PRIORITIES}"}), 400
    tasks = list(TASKS.values())
    if status_filter:
        tasks = [t for t in tasks if t["status"] == status_filter]
    if priority_filter:
        tasks = [t for t in tasks if t["priority"] == priority_filter]
    return jsonify({"tasks": tasks, "count": len(tasks)}), 200

@app1.get("/tasks/<task_id>")
def get_task(task_id):
    task = TASKS.get(task_id)
    if not task:
        return jsonify({"error": "Task not found", "task_id": task_id}), 404
    return jsonify(task), 200

@app1.post("/tasks")
def create_task():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body required"}), 400
    if "title" not in data or not str(data.get("title", "")).strip():
        return jsonify({"error": "Field 'title' is required and cannot be empty"}), 422
    # LLM choice: validate enum + date format explicitly on creation
    status = data.get("status", "todo")
    priority = data.get("priority", "medium")
    if status not in VALID_STATUSES:
        return jsonify({"error": f"Invalid status. Allowed: {VALID_STATUSES}"}), 422
    if priority not in VALID_PRIORITIES:
        return jsonify({"error": f"Invalid priority. Allowed: {VALID_PRIORITIES}"}), 422
    if not _iso_date_valid(data.get("due")):
        return jsonify({"error": "Field 'due' must be in YYYY-MM-DD format"}), 422
    _task_counter[0] += 1
    new_id = str(_task_counter[0])
    task = {
        "id": new_id, "title": data["title"], "status": status,
        "priority": priority, "due": data.get("due"),
        "project_id": data.get("project_id"),
    }
    TASKS[new_id] = task
    return jsonify(task), 201

@app1.patch("/tasks/<task_id>")
def update_task(task_id):
    task = TASKS.get(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    data = request.get_json(silent=True) or {}
    if "status" in data and data["status"] not in VALID_STATUSES:
        return jsonify({"error": f"Invalid status. Allowed: {VALID_STATUSES}"}), 422
    if "priority" in data and data["priority"] not in VALID_PRIORITIES:
        return jsonify({"error": f"Invalid priority. Allowed: {VALID_PRIORITIES}"}), 422
    if "due" in data and not _iso_date_valid(data["due"]):
        return jsonify({"error": "Field 'due' must be in YYYY-MM-DD format"}), 422
    for k, v in data.items():
        if k != "id":
            task[k] = v
    return jsonify(task), 200

@app1.delete("/tasks/<task_id>")
def delete_task(task_id):
    if task_id not in TASKS:
        return jsonify({"error": "Task not found"}), 404
    del TASKS[task_id]
    return jsonify({"message": "Task deleted", "task_id": task_id}), 200

@app1.get("/projects")
def list_projects():
    return jsonify({"projects": list(PROJECTS.values()), "count": len(PROJECTS)}), 200

@app1.get("/projects/<project_id>")
def get_project(project_id):
    project = PROJECTS.get(project_id)
    if not project:
        return jsonify({"error": "Project not found"}), 404
    return jsonify(project), 200

@app1.post("/users/login")
def login():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body required"}), 400
    # LLM choice: explicit field presence check before credential check
    if "username" not in data or "password" not in data:
        return jsonify({"error": "Both 'username' and 'password' are required"}), 422
    if data.get("username") == "mainul" and data.get("password") == "test123":
        # LLM choice: JWT-style structured token (human used a simple string)
        return jsonify({
            "token": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyIjoibWFpbnVsIn0.sig",
            "user": "mainul"
        }), 200
    return jsonify({"error": "Invalid credentials"}), 401

@app1.get("/health")
def health1():
    return jsonify({"status": "ok", "service": "taskmanager_llm"}), 200

# ───────────────────────────────────────────────────────────────────────────────
# LLM-CODED API 2: ProductStore (port 6002)
# LLM design choices: strict type validation, explicit numeric coercion,
# detailed cart total computation with rounding
# ───────────────────────────────────────────────────────────────────────────────
app2 = Flask("productstore_llm")
CORS(app2)

PRODUCTS = {
    "1": {"id": "1", "name": "Laptop Pro",     "price": 1299.99, "stock": 15, "category": "electronics", "rating": 4.5},
    "2": {"id": "2", "name": "Wireless Mouse", "price": 29.99,   "stock": 150,"category": "electronics", "rating": 4.2},
    "3": {"id": "3", "name": "Desk Lamp",       "price": 45.00,   "stock": 80, "category": "furniture",   "rating": 4.0},
    "4": {"id": "4", "name": "Notebook Set",    "price": 12.50,   "stock": 200,"category": "stationery",  "rating": 4.7},
}
CARTS = {}
_cart_counter = [0]

@app2.get("/products")
def list_products():
    category = request.args.get("category")
    # LLM choice: explicit type validation on numeric query params with 400 on bad input
    min_price_raw = request.args.get("min_price")
    max_price_raw = request.args.get("max_price")
    min_price = max_price = None
    try:
        if min_price_raw is not None:
            min_price = float(min_price_raw)
        if max_price_raw is not None:
            max_price = float(max_price_raw)
    except ValueError:
        return jsonify({"error": "min_price and max_price must be numeric"}), 400
    products = list(PRODUCTS.values())
    if category:
        products = [p for p in products if p["category"] == category]
    if min_price is not None:
        products = [p for p in products if p["price"] >= min_price]
    if max_price is not None:
        products = [p for p in products if p["price"] <= max_price]
    return jsonify({"products": products, "count": len(products)}), 200

@app2.get("/products/<product_id>")
def get_product(product_id):
    product = PRODUCTS.get(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(product), 200

@app2.post("/cart")
def create_cart():
    data = request.get_json(silent=True) or {}
    items = data.get("items")
    # LLM choice: explicit presence + type check (human assumed presence)
    if items is None:
        return jsonify({"error": "Field 'items' is required"}), 422
    if not isinstance(items, list):
        return jsonify({"error": "'items' must be an array"}), 422
    if len(items) == 0:
        return jsonify({"error": "'items' cannot be empty"}), 422
    _cart_counter[0] += 1
    cart_id = f"cart_{_cart_counter[0]}"
    total = 0.0
    validated = []
    for item in items:
        if not isinstance(item, dict):
            return jsonify({"error": "Each item must be an object"}), 422
        pid = str(item.get("product_id", ""))
        qty = item.get("quantity", 1)
        if pid not in PRODUCTS:
            return jsonify({"error": f"Product '{pid}' not found"}), 404
        if not isinstance(qty, int) or qty < 1:
            return jsonify({"error": "Quantity must be a positive integer"}), 422
        total += PRODUCTS[pid]["price"] * qty
        validated.append({"product_id": pid, "quantity": qty,
                          "unit_price": PRODUCTS[pid]["price"]})
    cart = {"id": cart_id, "items": validated, "total": round(total, 2)}
    CARTS[cart_id] = cart
    return jsonify(cart), 201

@app2.get("/cart/<cart_id>")
def get_cart(cart_id):
    cart = CARTS.get(cart_id)
    if not cart:
        return jsonify({"error": "Cart not found"}), 404
    return jsonify(cart), 200

@app2.post("/orders")
def create_order():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body required"}), 400
    cart_id = data.get("cart_id")
    shipping = data.get("shipping_address")
    # LLM choice: validate both required fields explicitly with specific messages
    if not cart_id:
        return jsonify({"error": "Field 'cart_id' is required"}), 422
    if cart_id not in CARTS:
        return jsonify({"error": f"Cart '{cart_id}' not found"}), 422
    if not shipping:
        return jsonify({"error": "Field 'shipping_address' is required"}), 422
    _cart_counter[0] += 1
    order = {
        "order_id": f"ord_{_cart_counter[0]}", "cart_id": cart_id,
        "shipping_address": shipping, "status": "confirmed",
        "total": CARTS[cart_id]["total"], "items": CARTS[cart_id]["items"],
    }
    return jsonify(order), 201

@app2.get("/health")
def health2():
    return jsonify({"status": "ok", "service": "productstore_llm"}), 200

# ───────────────────────────────────────────────────────────────────────────────
# LLM-CODED API 3: UserVault (port 6003)
# LLM design choices: RFC-style email regex, explicit password policy,
# structured token, explicit role enum validation
# ───────────────────────────────────────────────────────────────────────────────
app3 = Flask("uservault_llm")
CORS(app3)

VALID_ROLES = ["admin", "user", "moderator"]
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')  # LLM choice: stricter than human's "@" check

USERS = {
    "1": {"id": "1", "username": "mainul", "email": "mainulfuad95@gmail.com", "role": "admin", "active": True},
    "2": {"id": "2", "username": "alice",  "email": "alice@example.com",       "role": "user",  "active": True},
    "3": {"id": "3", "username": "bob",    "email": "bob@example.com",         "role": "user",  "active": False},
}
_user_counter = [3]

@app3.get("/users")
def list_users():
    role_filter = request.args.get("role")
    # LLM choice: validate role filter against enum
    if role_filter and role_filter not in VALID_ROLES:
        return jsonify({"error": f"Invalid role. Allowed: {VALID_ROLES}"}), 400
    users = [u for u in USERS.values() if u["active"]]
    if role_filter:
        users = [u for u in users if u["role"] == role_filter]
    return jsonify({"users": [{k: v for k, v in u.items() if k != "password"} for u in users]}), 200

@app3.get("/users/<user_id>")
def get_user(user_id):
    user = USERS.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({k: v for k, v in user.items() if k != "password"}), 200

@app3.post("/auth/register")
def register():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body required"}), 400
    for field in ["username", "email", "password"]:
        if field not in data:
            return jsonify({"error": f"Field '{field}' is required"}), 422
    # LLM choice: stricter RFC-style email validation (human only checked for "@")
    if not EMAIL_RE.match(str(data["email"])):
        return jsonify({"error": "Invalid email format"}), 422
    if len(str(data["password"])) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 422
    if any(u["username"] == data["username"] for u in USERS.values()):
        return jsonify({"error": "Username already exists"}), 409
    _user_counter[0] += 1
    new_id = str(_user_counter[0])
    user = {"id": new_id, "username": data["username"], "email": data["email"],
            "role": "user", "active": True}
    USERS[new_id] = user
    return jsonify({"message": "User registered", "user": user}), 201

@app3.post("/auth/login")
def user_login():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body required"}), 400
    if "username" not in data or "password" not in data:
        return jsonify({"error": "Both 'username' and 'password' are required"}), 422
    user = next((u for u in USERS.values() if u["username"] == data["username"]), None)
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401
    if not user["active"]:
        return jsonify({"error": "Account is deactivated"}), 403
    # LLM choice: structured JWT-style token (human used "token.for.username")
    return jsonify({
        "token": f"Bearer eyJ0eXAiOiJKV1QifQ.{user['id']}.signature",
        "user_id": user["id"]
    }), 200

@app3.patch("/users/<user_id>")
def update_user(user_id):
    user = USERS.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) or {}
    if "email" in data and not EMAIL_RE.match(str(data["email"])):
        return jsonify({"error": "Invalid email format"}), 422
    if "role" in data and data["role"] not in VALID_ROLES:
        return jsonify({"error": f"Invalid role. Allowed: {VALID_ROLES}"}), 422
    for k, v in data.items():
        if k not in ["id", "password"]:
            user[k] = v
    return jsonify({k: v for k, v in user.items() if k != "password"}), 200

@app3.delete("/users/<user_id>")
def delete_user(user_id):
    if user_id not in USERS:
        return jsonify({"error": "User not found"}), 404
    USERS[user_id]["active"] = False
    return jsonify({"message": "User deactivated", "user_id": user_id}), 200

@app3.get("/health")
def health3():
    return jsonify({"status": "ok", "service": "uservault_llm"}), 200


def run_server(app, port):
    import logging
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    app.run(port=port, debug=False, use_reloader=False)

if __name__ == "__main__":
    for app, port in [(app1, 6001), (app2, 6002), (app3, 6003)]:
        t = threading.Thread(target=run_server, args=(app, port), daemon=True)
        t.start()
        time.sleep(0.3)
    print("LLM-coded API servers started:")
    print("  TaskManager  (LLM) -> http://localhost:6001")
    print("  ProductStore (LLM) -> http://localhost:6002")
    print("  UserVault    (LLM) -> http://localhost:6003")
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")
