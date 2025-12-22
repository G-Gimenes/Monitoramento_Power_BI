from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime

default_args = {
    "start_date": datetime(2025, 12, 16),
    "retries": 1,
}

with DAG(
    dag_id="PowerBI_Zabbix",
    default_args=default_args,
    schedule_interval="*/30 * * * *",
    catchup=False,
    tags=["Zabbix", "Monitoramento"]
) as dag:

    log_inicio = BashOperator(
        task_id="log_inicio",
        bash_command='echo "--- Iniciando coleta PowerBI -> Zabbix ---"'
    )

    job_powerbi = BashOperator(
        task_id="rodar_coleta",
        bash_command="""
        ulimit -v 1048576;
        /airflow/airflow_env/bin/python /opt/Projetos/Monitoramento/power_monitor_V2.py
        """,
    )

    log_fim = BashOperator(
        task_id="log_fim",
        bash_command='echo "--- Finalizou coleta PowerBI -> Zabbix ---"'
    )

    log_inicio >> job_powerbi >> log_fim