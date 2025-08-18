"""
Template-based Pipeline DAG
This DAG uses a template approach where the DAG structure is static but behavior is dynamic.
New pipelines can be added by just pushing YAML + scripts - no Airflow restart needed.
"""

import os
import yaml
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.kubernetes_pod import KubernetesPodOperator
from airflow.operators.python import PythonOperator
from airflow.models import Variable
from kubernetes.client import models as k8s


def get_pipeline_configs(**context):
    """
    Dynamic function to get pipeline configurations at runtime.
    This runs every time the DAG executes, so new pipelines are automatically discovered.
    """
    pipeline_configs = {}
    pipeline_dir = os.path.join(os.path.dirname(__file__), '..', 'pipeline')
    
    if not os.path.exists(pipeline_dir):
        print(f"Pipeline directory not found: {pipeline_dir}")
        return pipeline_configs
    
    for pipeline_name in os.listdir(pipeline_dir):
        pipeline_path = os.path.join(pipeline_dir, pipeline_name)
        if os.path.isdir(pipeline_path):
            # Look for YAML files in the pipeline directory
            yaml_files = [f for f in os.listdir(pipeline_path) if f.endswith(('.yaml', '.yml'))]
            
            if yaml_files:
                yaml_file = yaml_files[0]
                yaml_path = os.path.join(pipeline_path, yaml_file)
                
                try:
                    with open(yaml_path, 'r') as file:
                        config = yaml.safe_load(file)
                        
                    # Extract pipeline name from config
                    if config and 'pipeline' in config and 'name' in config['pipeline']:
                        pipeline_name_from_yaml = config['pipeline']['name']
                        pipeline_configs[pipeline_name_from_yaml] = config
                        print(f"Discovered pipeline: {pipeline_name_from_yaml}")
                        
                except Exception as e:
                    print(f"Error loading YAML from {yaml_path}: {e}")
    
    # Store in XCom for downstream tasks to use
    context['task_instance'].xcom_push(key='pipeline_configs', value=pipeline_configs)
    return pipeline_configs


def create_pipeline_task(task_name, pipeline_name, pipeline_config, **context):
    """
    Dynamic function to create and execute pipeline-specific tasks.
    This runs at runtime, so it can access the latest pipeline configurations.
    """
    # Get pipeline configs from XCom
    pipeline_configs = context['task_instance'].xcom_pull(key='pipeline_configs', task_ids='discover_pipelines')
    
    if pipeline_name not in pipeline_configs:
        raise ValueError(f"Pipeline {pipeline_name} not found in configurations")
    
    config = pipeline_configs[pipeline_name]
    image = config.get('image', 'default-image:latest')
    
    # Task-specific configurations
    task_configs = {
        'check_for_new_data': {
            'cmds': ['python', '-c', 'print("Checking for new data")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'download_to_landing': {
            'cmds': ['python', f'/app/{pipeline_name}/download.py'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'landing_to_cleaned': {
            'cmds': ['python', '-c', 'print("Processing landing to cleaned")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'ingest_data': {
            'cmds': ['python', '-c', 'print("Ingesting data")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'create_view_if_selected': {
            'cmds': ['python', '-c', 'print("Creating view if selected")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'data_quality_checks': {
            'cmds': ['python', '-c', 'print("Running data quality checks")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'alert_channels': {
            'cmds': ['python', '-c', 'print("Sending alerts")'],
            'arguments': ['--pipeline', pipeline_name]
        }
    }
    
    if task_name not in task_configs:
        raise ValueError(f"Unknown task: {task_name}")
    
    task_config = task_configs[task_name]
    
    # Create and return KubernetesPodOperator
    return KubernetesPodOperator(
        task_id=f'{pipeline_name}_{task_name}',
        namespace='default',
        image=image,
        cmds=task_config['cmds'],
        arguments=task_config['arguments'],
        # Kubernetes specific configurations
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        # Resource limits
        resources=k8s.V1ResourceRequirements(
            requests={
                'memory': '128Mi',
                'cpu': '100m'
            },
            limits={
                'memory': '256Mi',
                'cpu': '200m'
            }
        )
    )


def execute_pipeline_stage(stage_name, **context):
    """
    Execute a specific stage for all discovered pipelines.
    This function runs dynamically and can handle any number of pipelines.
    """
    # Get pipeline configs from XCom
    pipeline_configs = context['task_instance'].xcom_pull(key='pipeline_configs', task_ids='discover_pipelines')
    
    if not pipeline_configs:
        print("No pipelines found to execute")
        return
    
    print(f"Executing {stage_name} for {len(pipeline_configs)} pipelines")
    
    # For each pipeline, execute the stage
    for pipeline_name, pipeline_config in pipeline_configs.items():
        print(f"Processing {stage_name} for pipeline: {pipeline_name}")
        
        # Create and execute the task
        task = create_pipeline_task(stage_name, pipeline_name, pipeline_config, **context)
        # Note: In a real implementation, you'd need to handle task execution differently
        # This is a simplified example


# DAG definition - this is static but the behavior is dynamic
default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'template_pipeline_dag',
    default_args=default_args,
    description='Template-based pipeline DAG that dynamically discovers and executes pipelines',
    schedule_interval='@daily',
    catchup=False,
    tags=['template', 'dynamic', 'pipeline']
)

# Discovery task - runs first to find all pipelines
discover_pipelines = PythonOperator(
    task_id='discover_pipelines',
    python_callable=get_pipeline_configs,
    provide_context=True,
    dag=dag
)

# Stage execution tasks - these run dynamically based on discovered pipelines
check_data = PythonOperator(
    task_id='check_for_new_data',
    python_callable=execute_pipeline_stage,
    op_kwargs={'stage_name': 'check_for_new_data'},
    provide_context=True,
    dag=dag
)

download_data = PythonOperator(
    task_id='download_to_landing',
    python_callable=execute_pipeline_stage,
    op_kwargs={'stage_name': 'download_to_landing'},
    provide_context=True,
    dag=dag
)

process_data = PythonOperator(
    task_id='landing_to_cleaned',
    python_callable=execute_pipeline_stage,
    op_kwargs={'stage_name': 'landing_to_cleaned'},
    provide_context=True,
    dag=dag
)

ingest_data = PythonOperator(
    task_id='ingest_data',
    python_callable=execute_pipeline_stage,
    op_kwargs={'stage_name': 'ingest_data'},
    provide_context=True,
    dag=dag
)

create_view = PythonOperator(
    task_id='create_view_if_selected',
    python_callable=execute_pipeline_stage,
    op_kwargs={'stage_name': 'create_view_if_selected'},
    provide_context=True,
    dag=dag
)

quality_checks = PythonOperator(
    task_id='data_quality_checks',
    python_callable=execute_pipeline_stage,
    op_kwargs={'stage_name': 'data_quality_checks'},
    provide_context=True,
    dag=dag
)

send_alerts = PythonOperator(
    task_id='alert_channels',
    python_callable=execute_pipeline_stage,
    op_kwargs={'stage_name': 'alert_channels'},
    provide_context=True,
    dag=dag
)

# Define task dependencies
discover_pipelines >> check_data >> download_data >> process_data >> ingest_data >> create_view >> quality_checks >> send_alerts 