from datetime import datetime 
from airflow import DAG 
from airflow.operators.bash import BashOperator 
 
with DAG( 
    dag_id="suez_canal_intelligence_pipeline", 
    start_date=datetime(2026, 1, 1), 
    schedule="@daily", 
    catchup=False, 
    tags=["suez_canal", "medallion", "2026_partial_cutoff_2026_12_04"], 
) as dag: 
    run_etl = BashOperator( 
        task_id="run_medallion_etl", 
        bash_command="python3 /opt/project/09_Python_ETL/run_pipeline.py", 
    ) 
    export_bi = BashOperator( 
        task_id="export_bi_views", 
        bash_command="python3 /opt/project/09_Python_ETL/export_views_for_bi.py", 
    ) 
    run_etl >> export_bi 
