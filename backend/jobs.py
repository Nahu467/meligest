from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, date, timedelta
from config import REFRESH_TOKENS_HOURS, UPDATE_ITEMS_HOURS, UPDATE_VISITS_HOURS, REVIVE_DEFAULT_DAYS_WITHOUT_VISITS
from ml_tokens import refrescar_todos_los_tokens
from db import conectar_db
from ml_client import get_item_from_ml, get_item_visits
import json

scheduler = BackgroundScheduler()

def job_refresh_tokens():
    print(f"[{datetime.now()}] JOB: refresh tokens")
    resumen = refrescar_todos_los_tokens()
    print("Resumen:", resumen)

def job_update_items():
    print(f"[{datetime.now()}] JOB: update items metadata")
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, seller_id FROM items")
    rows = cursor.fetchall()
    for item_id, seller_id in rows:
        r = get_item_from_ml(item_id, seller_id)
        if r and r.status_code == 200:
            try:
                data = r.json()
            except Exception:
                continue
            cursor2 = conn.cursor()
            cursor2.execute(
                "UPDATE items SET title=%s, price=%s, available_quantity=%s, sold_quantity=%s, status=%s, json_raw=%s, last_checked=NOW() WHERE id=%s",
                (data.get("title"), data.get("price"), data.get("available_quantity"), data.get("sold_quantity"), data.get("status"), json.dumps(data), item_id)
            )
            conn.commit()
            cursor2.close()
    cursor.close()
    conn.close()

def job_update_visits():
    print(f"[{datetime.now()}] JOB: update visits")
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, seller_id FROM items")
    rows = cursor.fetchall()
    for item_id, seller_id in rows:
        token = None
        cursor2 = conn.cursor()
        cursor2.execute("SELECT access_token FROM seller_credentials WHERE seller_id = %s", (seller_id,))
        rtoken = cursor2.fetchone()
        cursor2.close()
        if rtoken:
            token = rtoken[0]
        r = get_item_visits(item_id, access_token=token)
        if r and r.status_code == 200:
            try:
                data = r.json()
            except Exception:
                continue
            today = date.today()
            cursor3 = conn.cursor()
            total = data.get("total_visits", 0) or 0
            visits_detail = json.dumps(data.get("visits_detail")) if data.get("visits_detail") else None
            try:
                cursor3.execute(
                    "INSERT INTO item_visits (item_id, seller_id, date, total_visits, visits_detail) VALUES (%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE total_visits=%s, visits_detail=%s, created_at=NOW()",
                    (item_id, seller_id, today, total, visits_detail, total, visits_detail)
                )
                conn.commit()
            except Exception as e:
                print("Error insert visits:", e)
            cursor3.close()
    cursor.close()
    conn.close()

def job_revive_scan():
    print(f"[{datetime.now()}] JOB: revive scan")
    conn = conectar_db()
    cursor = conn.cursor(dictionary=True)
    lookback = date.today() - timedelta(days=REVIVE_DEFAULT_DAYS_WITHOUT_VISITS)
    sql = (
        "SELECT i.id as item_id, i.seller_id "
        "FROM items i "
        "LEFT JOIN item_visits iv ON iv.item_id = i.id AND iv.date >= %s "
        "GROUP BY i.id HAVING SUM(IFNULL(iv.total_visits,0)) = 0"
    )
    cursor.execute(sql, (lookback,))
    rows = cursor.fetchall()
    for r in rows:
        try:
            cursor2 = conn.cursor()
            cursor2.execute(
                "INSERT INTO revive_log (item_id, seller_id, action, status, notes) VALUES (%s,%s,%s,%s,%s)",
                (r["item_id"], r["seller_id"], "closed_then_republish", "pending", json.dumps({"auto": True}))
            )
            conn.commit()
            cursor2.close()
        except Exception as e:
            print("revive_log insert error", e)
    cursor.close()
    conn.close()

def start_scheduler():
    scheduler.add_job(job_refresh_tokens, "interval", hours=REFRESH_TOKENS_HOURS, id="refresh_tokens")
    scheduler.add_job(job_update_items, "interval", hours=UPDATE_ITEMS_HOURS, id="update_items")
    scheduler.add_job(job_update_visits, "interval", hours=UPDATE_VISITS_HOURS, id="update_visits")
    scheduler.add_job(job_revive_scan, "interval", hours=24, id="revive_scan")
    scheduler.start()
