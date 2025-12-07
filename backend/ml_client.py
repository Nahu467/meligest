import requests
from db import conectar_db
from config import ML_API_BASE

def get_access_token_for_seller(seller_id):
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute("SELECT access_token FROM seller_credentials WHERE seller_id = %s", (seller_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row[0] if row else None

def api_get(url, access_token=None, params=None):
    headers = {"Accept": "application/json"}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    r = requests.get(url, headers=headers, params=params, timeout=30)
    return r

def get_item_from_ml(item_id, seller_id=None):
    url = f"{ML_API_BASE}/items/{item_id}"
    token = get_access_token_for_seller(seller_id) if seller_id else None
    return api_get(url, access_token=token)

def get_item_visits(item_id, access_token=None):
    url = f"{ML_API_BASE}/items/{item_id}/visits"
    return api_get(url, access_token=access_token)

def put_item_update(item_id, payload, access_token):
    url = f"{ML_API_BASE}/items/{item_id}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    r = requests.put(url, headers=headers, json=payload, timeout=30)
    return r
