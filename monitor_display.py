import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import oracledb
import os

st.set_page_config(page_title="Monitoramento BI", layout="wide")

# Oracle
# ⚠️ Substitua pelo caminho correto do seu Instant Client
oracledb.init_oracle_client(lib_dir=r"C:\\Oracle\\instantclient_xx_xx")

@st.cache_resource
def get_connection():
    return oracledb.connect(
        user=os.environ.get("ORACLE_USER", "SEU_USUARIO"),        # placeholder
        password=os.environ.get("ORACLE_PASSWORD", "SUA_SENHA"),  # placeholder
        dsn="SEU_DSN"                                             # placeholder
    )
conn = get_connection()

# Query
QUERY = """
SELECT 
    t.NOME,
    t.WORKSPACE,
    MAX(t.DATA_ANALISE) AS ULTIMA_DATA_ANALISE,
    MAX(t.STATUS) KEEP (DENSE_RANK LAST ORDER BY t.DATA_ANALISE) AS ULTIMO_STATUS,
    SUM(CASE WHEN UPPER(t.STATUS) IN ('COMPLETED','SUCCEEDED') THEN 1 ELSE 0 END) AS QTD_COMPLETED,
    SUM(CASE WHEN UPPER(t.STATUS) = 'FAILED' THEN 1 ELSE 0 END) AS QTD_FAILED,
    MAX(t.ERRO_MSG) KEEP (DENSE_RANK LAST ORDER BY t.DATA_ANALISE) AS ULTIMO_ERRO_MSG
FROM MONITORAMENTO_BI t
WHERE UPPER(t.STATUS) IN ('COMPLETED','SUCCEEDED','FAILED')
  AND UPPER(TRIM(t.WORKSPACE)) NOT IN ('HOMOLOGAÇÃO','PAINEL (TESTE)')
  AND UPPER(TRIM(t.NOME)) <> 'USAGE METRICS REPORT'
GROUP BY t.NOME, t.WORKSPACE
ORDER BY t.WORKSPACE, t.NOME
"""

@st.cache_data(ttl=300)
def load_data():
    return pd.read_sql(QUERY, conn)
df = load_data()

# KPIs
total_success = int(df["QTD_COMPLETED"].sum())
total_failed = int(df["QTD_FAILED"].sum())
total = total_success + total_failed
percent_success = (total_success / total) * 100 if total > 0 else 0

# Gauge
fig = go.Figure(go.Indicator(
    mode="gauge+number",
    value=percent_success,
    number={"suffix": "%"},
    title={"text": "Taxa de Sucesso"},
    gauge={
        "axis": {"range": [0, 100]},
        "bar": {"color": "green"},
        "steps": [
            {"range": [0, 50], "color": "red"},
            {"range": [50, 80], "color": "orange"},
            {"range": [80, 100], "color": "lightgreen"}
        ]
    }
))

# Renomeia colunas
df = df.rename(columns={
    "NOME": "Painel",
    "WORKSPACE": "Departamento",
    "ULTIMA_DATA_ANALISE": "Última Análise",
    "ULTIMO_STATUS": "Status",
    "QTD_COMPLETED": "QTD_COMPLETED",
    "QTD_FAILED": "QTD_FAILED",
    "ULTIMO_ERRO_MSG": "Erro"
})

# Limpa "Sem erro"
df["Erro"] = df["Erro"].apply(lambda x: "" if str(x).strip().upper() == "SEM ERRO" else x)

# Formata data
df["Última Análise"] = pd.to_datetime(df["Última Análise"]).dt.strftime("%d/%m/%Y %H:%M")

# CSS
st.markdown("""
<style>
.small-card .stMetric {
    font-size: 14px !important;
    padding: 0;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    "<h1 style='margin-bottom:40px;'>📊 Monitoramento BI</h1>",
    unsafe_allow_html=True
)

# Layout
col_left, col_right = st.columns([1, 2])

with col_left:
    c1, c2, c3 = st.columns(3)
    c1.metric("✅ Total Sucesso", total_success)
    c2.metric("❌ Total Falhas", total_failed)
    c3.metric("📈 Taxa de Sucesso", f"{percent_success:.2f}%")
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("📋 Detalhes dos Relatórios")

    def highlight_status(row):
        status = str(row["Status"]).strip().lower()
        bg = "#79e999" if status == "completed" else "#d44545"
        return [f"background-color: {bg}"] * len(row)

    styled = df[["Departamento", "Painel", "Última Análise", "Status", "QTD_COMPLETED", "QTD_FAILED", "Erro"]].style.apply(highlight_status, axis=1)
    styled = styled.set_table_styles(
        [
            {"selector": "td", "props": [("font-size", "12px")]},
            {"selector": "th", "props": [("font-size", "13px")]}
        ]
    )
    st.table(styled)