from datetime import datetime, timedelta, timezone
import requests
import oracledb
import unicodedata
import sys
import urllib3
import os

# =========================================================
# CONFIGURAÇÕES (usar variáveis de ambiente)
# =========================================================

TENANT_ID = os.environ.get("TENANT_ID", "SEU_TENANT_ID")
CLIENT_ID = os.environ.get("CLIENT_ID", "SEU_CLIENT_ID")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET", "SEU_CLIENT_SECRET")
USERNAME = os.environ.get("PBI_USERNAME", "SEU_USUARIO")
PASSWORD = os.environ.get("PBI_PASSWORD", "SUA_SENHA")
RESOURCE = "https://analysis.windows.net/powerbi/api"

ORACLE_DSN = os.environ.get("ORACLE_DSN", "SEU_DSN")
ORACLE_USER = os.environ.get("ORACLE_USER", "SEU_USUARIO_ORACLE")
ORACLE_PASS = os.environ.get("ORACLE_PASS", "SUA_SENHA_ORACLE")

# Oracle Instant Client (THICK MODE)
ORACLE_CLIENT_PATH = os.environ.get("ORACLE_CLIENT_PATH", "/opt/oracle/instantclient_xx_xx")

# Fuso horário UTC-4 (Cuiabá)
LOCAL_TZ = timezone(timedelta(hours=-4))

# Remove warning de SSL (ambiente corporativo)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# =========================================================
# FUNÇÕES AUXILIARES
# =========================================================

def normalizar(texto: str) -> str:
    return (
        unicodedata.normalize("NFKD", texto)
        .encode("ASCII", "ignore")
        .decode()
        .strip()
        .lower()
    )

def parse_iso8601(dt_str):
    if not dt_str:
        return None
    if "." in dt_str:
        date_part, frac = dt_str.split(".")
        frac = frac.rstrip("Z")
        frac = (frac + "000000")[:6]
        dt_str = f"{date_part}.{frac}+00:00"
    else:
        dt_str = dt_str.replace("Z", "+00:00")
    return datetime.fromisoformat(dt_str)

# =========================================================
# PROCESSO PRINCIPAL
# =========================================================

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
        sys.exit(1)

    headers = {"Authorization": f"Bearer {token}"}

    # -----------------------------------------------------
    # ORACLE — THICK MODE
    # -----------------------------------------------------
    try:
        if not os.path.isdir(ORACLE_CLIENT_PATH):
            print(f"❌ Oracle Instant Client não encontrado em {ORACLE_CLIENT_PATH}")
            sys.exit(1)

        oracledb.init_oracle_client(lib_dir=ORACLE_CLIENT_PATH)
        conn = oracledb.connect(user=ORACLE_USER, password=ORACLE_PASS, dsn=ORACLE_DSN)
        cur = conn.cursor()
    except Exception as e:
        print("❌ Erro ao conectar no Oracle:", e)
        sys.exit(1)

    # -----------------------------------------------------
    # WORKSPACES
    # -----------------------------------------------------
    try:
        groups = requests.get("https://api.powerbi.com/v1.0/myorg/groups",
                              headers=headers, verify=False, timeout=30).json()
    except Exception as e:
        print("❌ Erro ao consultar workspaces:", e)
        sys.exit(1)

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

            if not refreshes.get("value"):
                continue

            last_refresh = refreshes["value"][0]
            status_text = last_refresh.get("status", "Em andamento")
            error_msg = (
                last_refresh.get("error", {}).get("message")
                or ("Sem erro" if status_text.lower() != "failed" else "Falha ao atualizar o modelo semântico")
            )

            end_time = last_refresh.get("endTime") or last_refresh.get("startTime")
            dt_utc = parse_iso8601(end_time) or datetime.now(timezone.utc)
            dt_local = dt_utc.astimezone(LOCAL_TZ)

            try:
                cur.execute("""
                    INSERT INTO MONITORAMENTO_BI
                        (NOME, WORKSPACE, DATA_ANALISE, STATUS, ERRO_MSG)
                    VALUES (:1, :2, :3, :4, :5)
                """, (dataset_name, group_name, dt_local, status_text, error_msg))
                print(f"✅ {status_text} | {group_name} > {dataset_name} | {dt_local}")
            except Exception as e:
                print("❌ Erro ao inserir no Oracle:", e)

    conn.commit()
    cur.close()
    conn.close()
    print("🏁 Finalizado com sucesso")

if __name__ == "__main__":
    collect_powerbi_metrics()