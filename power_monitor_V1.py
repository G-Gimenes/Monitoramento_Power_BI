from datetime import datetime, timedelta, timezone
import requests
import oracledb
import os
import unicodedata

# Configurações (use variáveis de ambiente ou placeholders)
TENANT_ID = os.environ.get("TENANT_ID", "SEU_TENANT_ID")
CLIENT_ID = os.environ.get("CLIENT_ID", "SEU_CLIENT_ID")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET", "SEU_CLIENT_SECRET")
USERNAME = os.environ.get("PBI_USERNAME", "SEU_USUARIO")
PASSWORD = os.environ.get("PBI_PASSWORD", "SUA_SENHA")
RESOURCE = "https://analysis.windows.net/powerbi/api"

ORACLE_DSN = os.environ.get("ORACLE_DSN", "SEU_DSN")
ORACLE_USER = os.environ.get("ORACLE_USER", "SEU_USUARIO_ORACLE")
ORACLE_PASS = os.environ.get("ORACLE_PASS", "SUA_SENHA_ORACLE")

# Fuso horário (UTC-4 Cuiabá)
LOCAL_TZ = timezone(timedelta(hours=-4))

def normalizar(texto):
    """Remove acentos e coloca em minúsculo para comparação segura"""
    return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode().strip().lower()

def collect_powerbi_metrics():
    print("🔑 Obtendo token de autenticação...")
    auth_url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/token"
    auth_data = {
        "grant_type": "password",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "resource": RESOURCE,
        "username": USERNAME,
        "password": PASSWORD
    }
    try:
        token_resp = requests.post(auth_url, data=auth_data, verify=False, timeout=30).json()
        token = token_resp["access_token"]
    except Exception as e:
        print("❌ Erro ao obter token:", e)
        return

    headers = {"Authorization": f"Bearer {token}"}

    try:
        oracle_path = os.environ.get("PATHOracle", r"C:\\Oracle\\instantclient_xx_xx")
        oracledb.init_oracle_client(lib_dir=oracle_path)
        conn = oracledb.connect(user=ORACLE_USER, password=ORACLE_PASS, dsn=ORACLE_DSN)
        cur = conn.cursor()
    except Exception as e:
        print("❌ Erro ao conectar no Oracle:", e)
        return

    try:
        groups = requests.get("https://api.powerbi.com/v1.0/myorg/groups",
                              headers=headers, verify=False, timeout=30).json()
    except Exception as e:
        print("❌ Erro ao consultar workspaces:", e)
        return

    for g in groups.get("value", []):
        group_id = g["id"]
        group_name = g["name"]

        if normalizar(group_name) in ["homologacao", "painel (teste)"]:
            print(f"⏭️ Ignorando workspace: {group_name}")
            continue

        try:
            datasets = requests.get(
                f"https://api.powerbi.com/v1.0/myorg/groups/{group_id}/datasets",
                headers=headers, verify=False, timeout=30
            ).json()
        except Exception as e:
            print(f"❌ Erro ao consultar datasets do workspace {group_name}: {e}")
            continue

        for ds in datasets.get("value", []):
            dataset_name = ds["name"]
            dataset_id = ds["id"]

            if normalizar(dataset_name) == "usage metrics report":
                print(f"⏭️ Ignorando dataset: {dataset_name}")
                continue

            try:
                refreshes = requests.get(
                    f"https://api.powerbi.com/v1.0/myorg/groups/{group_id}/datasets/{dataset_id}/refreshes",
                    headers=headers, verify=False, timeout=30
                ).json()
            except Exception as e:
                print(f"❌ Erro ao consultar refreshes do dataset {dataset_name}: {e}")
                continue

            if "value" in refreshes and refreshes["value"]:
                last_refresh = refreshes["value"][0]
                status_text = last_refresh.get("status", "Unknown")
                if status_text.lower() == "unknown":
                    status_text = "Em andamento"

                error_msg = last_refresh.get("error", {}).get("message")
                if not error_msg and status_text.lower() == "failed":
                    error_msg = "Falha ao atualizar o modelo semântico"
                elif not error_msg:
                    error_msg = "Sem erro"

                end_time = last_refresh.get("endTime")
                start_time = last_refresh.get("startTime")

                if end_time:
                    dt_utc = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
                elif start_time:
                    dt_utc = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
                else:
                    dt_utc = datetime.now(timezone.utc)

                dt_local = dt_utc.astimezone(LOCAL_TZ)

                try:
                    cur.execute("""
                        INSERT INTO MONITORAMENTO_BI (NOME, WORKSPACE, DATA_ANALISE, STATUS, ERRO_MSG)
                        VALUES (:1, :2, :3, :4, :5)
                    """, (
                        dataset_name,
                        group_name,
                        dt_local,
                        status_text,
                        error_msg
                    ))
                    print(f"✅ {status_text} | {group_name} > {dataset_name} | {dt_local} | {error_msg}")
                except Exception as e:
                    print("❌ Erro ao inserir no Oracle:", e)

    conn.commit()
    cur.close()
    conn.close()
    print("🏁 Finalizado")

if __name__ == "__main__":
    collect_powerbi_metrics()