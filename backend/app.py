from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from db import conectar_db
from jobs import start_scheduler
from ml_client import get_item_from_ml, put_item_update
from ml_tokens import refrescar_todos_los_tokens
from config import HOST, PORT, ENABLE_API_LOGS, REVIVE_DEFAULT_DISCOUNT_PERCENT, DEBUG
import json

app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

start_scheduler()

def log_api(seller_id, endpoint, method, response_code, notes=None):
    if not ENABLE_API_LOGS:
        return
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO api_logs (seller_id, endpoint, method, response_code, notes) VALUES (%s,%s,%s,%s,%s)",
        (seller_id, endpoint, method, response_code, notes)
    )
    conn.commit()
    cursor.close()
    conn.close()

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/items")
def items_page():
    return render_template("items.html")

@app.route("/revive")
def revive_page():
    return render_template("revive.html")

@app.route("/bulk")
def bulk_page():
    return render_template("bulk.html")

@app.route("/trends")
def trends_page():
    return render_template("trends.html")

@app.route("/sellers")
def sellers_page():
    return render_template("sellers.html")

@app.route("/logs")
def logs_page():
    return render_template("logs.html")

@app.route("/settings")
def settings_page():
    return render_template("settings.html")

# ---- API ----

@app.route("/api/sellers", methods=["GET"])
def api_sellers():
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nickname FROM sellers_data")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    sellers = [{"id": r[0], "nickname": r[1]} for r in rows]
    return jsonify(sellers)

@app.route("/api/sellers/<int:seller_id>/items", methods=["GET"])
def api_items_for_seller(seller_id):
    args = request.args
    status = args.get("status")
    q = args.get("q")
    page = int(args.get("page", 1))
    per_page = int(args.get("per_page", 50))
    offset = (page - 1) * per_page
    conn = conectar_db()
    cursor = conn.cursor(dictionary=True)
    base = "SELECT SQL_CALC_FOUND_ROWS * FROM items WHERE seller_id = %s"
    params = [seller_id]
    if status:
        base += " AND status = %s"
        params.append(status)
    if q:
        base += " AND title LIKE %s"
        params.append(f"%{q}%")
    base += " ORDER BY updated_at DESC LIMIT %s OFFSET %s"
    params += [per_page, offset]
    cursor.execute(base, tuple(params))
    items = cursor.fetchall()
    cursor.execute("SELECT FOUND_ROWS()")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return jsonify({"items": items, "total": total, "page": page, "per_page": per_page})

@app.route("/api/items/<int:item_id>", methods=["GET"])
def api_get_item(item_id):
    conn = conectar_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM items WHERE id = %s", (item_id,))
    local = cursor.fetchone()
    cursor.close()
    seller_id = local["seller_id"] if local else None
    ml_resp = get_item_from_ml(item_id, seller_id) if seller_id else None
    ml_json = None
    if ml_resp and ml_resp.status_code == 200:
        try:
            ml_json = ml_resp.json()
        except Exception:
            ml_json = None
    log_api(seller_id, f"/items/{item_id}", "GET", ml_resp.status_code if ml_resp else 0)
    return jsonify({"local": local, "ml": ml_json})

@app.route("/api/items/<int:item_id>", methods=["PUT"])
def api_update_item(item_id):
    payload = request.json or {}
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute("SELECT seller_id FROM items WHERE id = %s", (item_id,))
    row = cursor.fetchone()
    if not row:
        return jsonify({"error": "item not found"}), 404
    seller_id = row[0]
    cursor.execute("SELECT access_token FROM seller_credentials WHERE seller_id = %s", (seller_id,))
    tokrow = cursor.fetchone()
    if not tokrow or not tokrow[0]:
        return jsonify({"error": "no access token for seller"}), 400
    access_token = tokrow[0]
    allowed = {}
    if "price" in payload:
        allowed["price"] = payload["price"]
    if "available_quantity" in payload:
        allowed["available_quantity"] = payload["available_quantity"]
    if "status" in payload:
        allowed["status"] = payload["status"]
    r = put_item_update(item_id, allowed, access_token)
    log_api(seller_id, f"/items/{item_id}", "PUT", r.status_code if r else 0, notes=str(payload))
    if r.status_code in (200, 201):
        try:
            data = r.json()
            cursor.execute(
                "UPDATE items SET title=%s, price=%s, available_quantity=%s, status=%s, json_raw=%s, updated_at=NOW() WHERE id=%s",
                (data.get("title"), data.get("price"), data.get("available_quantity"), data.get("status"), json.dumps(data), item_id)
            )
            conn.commit()
        except Exception as e:
            print("Error updating local db", e)
        cursor.close()
        conn.close()
        return jsonify({"ok": True, "ml": r.json()})
    else:
        cursor.close()
        conn.close()
        return jsonify({"error": "ml error", "status_code": r.status_code, "text": r.text}), 400

@app.route("/api/tokens/refresh_all", methods=["POST"])
def api_refresh_tokens():
    resumen = refrescar_todos_los_tokens()
    return jsonify(resumen)


@app.route("/api/force_sync", methods=["POST"])
def api_force_sync():
    print(">>> FORCE SYNC REQUESTED")
    conn = conectar_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT seller_id, nickname, access_token FROM seller_credentials")
    sellers = cursor.fetchall()

    if not sellers:
        cursor.close()
        conn.close()
        return jsonify({"ok": False, "error": "No hay sellers en la base de datos"}), 400

    import requests, json

    total_items_importados = 0
    resultados = []

    for s in sellers:
        seller_id = s["seller_id"]
        token = s["access_token"]
        print(f">>> Sincronizando seller {seller_id}")

        url = f"https://api.mercadolibre.com/users/{seller_id}/items/search"
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(url, headers=headers, timeout=30)

        if r.status_code != 200:
            resultados.append({"seller_id": seller_id, "error": r.text})
            continue

        data = r.json()
        item_ids = data.get("results", [])

        for item_id in item_ids:
            r_item = requests.get(
                f"https://api.mercadolibre.com/items/{item_id}",
                headers=headers,
                timeout=30
            )
            if r_item.status_code != 200:
                continue

            item_json = r_item.json()

            cursor.execute("""                INSERT INTO items 
                (id, seller_id, title, price, available_quantity, sold_quantity, 
                 status, listing_type_id, permalink, json_raw)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE
                title=VALUES(title),
                price=VALUES(price),
                available_quantity=VALUES(available_quantity),
                sold_quantity=VALUES(sold_quantity),
                status=VALUES(status),
                listing_type_id=VALUES(listing_type_id),
                permalink=VALUES(permalink),
                json_raw=VALUES(json_raw)
            """, (
                item_json["id"],
                seller_id,
                item_json.get("title"),
                item_json.get("price"),
                item_json.get("available_quantity"),
                item_json.get("sold_quantity"),
                item_json.get("status"),
                item_json.get("listing_type_id"),
                item_json.get("permalink"),
                json.dumps(item_json)
            ))

            total_items_importados += 1

        conn.commit()
        resultados.append({"seller_id": seller_id, "items": len(item_ids)})

    cursor.close()
    conn.close()
    print(">>> SYNC COMPLETA")

    return jsonify({
        "ok": True,
        "total_items_importados": total_items_importados,
        "detalle": resultados
    })


if __name__ == "__main__":
    app.run(host=HOST, port=PORT, debug=DEBUG)
