import requests
from datetime import datetime, timedelta
from config import CLIENT_ID, CLIENT_SECRET, TOKEN_URL
from db import conectar_db

def refrescar_token_vendedor(seller_id, refresh_token):
    payload = {
        "grant_type": "refresh_token",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": refresh_token
    }
    headers = {
        "accept": "application/json",
        "content-type": "application/x-www-form-urlencoded"
    }
    try:
        response = requests.post(TOKEN_URL, headers=headers, data=payload, timeout=30)
        if response.status_code == 200:
            data = response.json()
            new_access_token = data.get("access_token")
            new_refresh_token = data.get("refresh_token")
            expires_in = data.get("expires_in", 21600)
            expires_at = datetime.now() + timedelta(seconds=expires_in)
            user_id = data.get("user_id")
            return {
                "success": True,
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "expires_at": expires_at,
                "user_id": user_id
            }
        else:
            return {"success": False, "error": f"HTTP {response.status_code}: {response.text}"}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Error de conexión: {e}"}

def actualizar_token_en_db(seller_id, access_token, refresh_token, expires_at):
    conn = conectar_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """UPDATE seller_credentials 
               SET access_token = %s, refresh_token = %s, expires_at = %s, last_token_refresh = NOW() 
               WHERE seller_id = %s""",
            (access_token, refresh_token, expires_at, seller_id)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"❌ Error actualizando BD para {seller_id}: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

def refrescar_todos_los_tokens():
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute("SELECT seller_id, nickname, refresh_token FROM seller_credentials")
    vendedores = cursor.fetchall()
    cursor.close()
    conn.close()

    if not vendedores:
        print("❌ No hay vendedores en la base de datos")
        return {"success": False, "msg": "no sellers"}

    resumen = {"exitosos": 0, "errores": 0, "detalles": []}
    for seller_id, nickname, refresh_token in vendedores:
        resultado = refrescar_token_vendedor(seller_id, refresh_token)
        if resultado["success"]:
            if actualizar_token_en_db(
                seller_id,
                resultado["access_token"],
                resultado["refresh_token"],
                resultado["expires_at"]
            ):
                resumen["exitosos"] += 1
                resumen["detalles"].append({"seller_id": seller_id, "status": "ok"})
            else:
                resumen["errores"] += 1
                resumen["detalles"].append({"seller_id": seller_id, "status": "db_error"})
        else:
            resumen["errores"] += 1
            resumen["detalles"].append({"seller_id": seller_id, "status": "refresh_error", "error": resultado["error"]})
    return resumen
