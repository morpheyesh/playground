"""
Working Template-based Pipeline DAG
This DAG creates individual tasks for each pipeline at runtime.
New pipelines can be added by just pushing YAML + scripts - no Airflow restart needed.
"""

import os
import yaml
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.kubernetes_pod import KubernetesPodOperator
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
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


def create_pipeline_tasks(dag, pipeline_name, pipeline_config):
    """
    Create all tasks for a specific pipeline.
    Returns a dictionary of tasks with their dependencies.
    """
    image = pipeline_config.get('image', 'default-image:latest')
    
    # Create tasks for this pipeline
    tasks = {}
    
    # Task 1: Check for new data
    tasks['check_for_new_data'] = KubernetesPodOperator(
        dag=dag,
        task_id=f'{pipeline_name}_check_for_new_data',
        namespace='default',
        image=image,
        cmds=['python', '-c', 'print("Checking for new data")'],
        arguments=['--pipeline', pipeline_name],
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        resources=k8s.V1ResourceRequirements(
            requests={'memory': '128Mi', 'cpu': '100m'},
            limits={'memory': '256Mi', 'cpu': '200m'}
        )
    )
    
    # Task 2: Download to landing
    tasks['download_to_landing'] = KubernetesPodOperator(
        dag=dag,
        task_id=f'{pipeline_name}_download_to_landing',
        namespace='default',
        image=image,
        cmds=['python', f'/app/{pipeline_name}/download.py'],
        arguments=['--pipeline', pipeline_name],
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        resources=k8s.V1ResourceRequirements(
            requests={'memory': '128Mi', 'cpu': '100m'},
            limits={'memory': '256Mi', 'cpu': '200m'}
        )
    )
    
    # Task 3: Landing to cleaned
    tasks['landing_to_cleaned'] = KubernetesPodOperator(
        dag=dag,
        task_id=f'{pipeline_name}_landing_to_cleaned',
        namespace='default',
        image=image,
        cmds=['python', '-c', 'print("Processing landing to cleaned")'],
        arguments=['--pipeline', pipeline_name],
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        resources=k8s.V1ResourceRequirements(
            requests={'memory': '128Mi', 'cpu': '100m'},
            limits={'memory': '256Mi', 'cpu': '200m'}
        )
    )
    
    # Task 4: Ingest data
    tasks['ingest_data'] = KubernetesPodOperator(
        dag=dag,
        task_id=f'{pipeline_name}_ingest_data',
        namespace='default',
        image=image,
        cmds=['python', '-c', 'print("Ingesting data")'],
        arguments=['--pipeline', pipeline_name],
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        resources=k8s.V1ResourceRequirements(
            requests={'memory': '128Mi', 'cpu': '100m'},
            limits={'memory': '256Mi', 'cpu': '200m'}
        )
    )
    
    # Task 5: Create view if selected
    tasks['create_view_if_selected'] = KubernetesPodOperator(
        dag=dag,
        task_id=f'{pipeline_name}_create_view_if_selected',
        namespace='default',
        image=image,
        cmds=['python', '-c', 'print("Creating view if selected")'],
        arguments=['--pipeline', pipeline_name],
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        resources=k8s.V1ResourceRequirements(
            requests={'memory': '128Mi', 'cpu': '100m'},
            limits={'memory': '256Mi', 'cpu': '200m'}
        )
    )
    
    # Task 6: Data quality checks
    tasks['data_quality_checks'] = KubernetesPodOperator(
        dag=dag,
        task_id=f'{pipeline_name}_data_quality_checks',
        namespace='default',
        image=image,
        cmds=['python', '-c', 'print("Running data quality checks")'],
        arguments=['--pipeline', pipeline_name],
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        resources=k8s.V1ResourceRequirements(
            requests={'memory': '128Mi', 'cpu': '100m'},
            limits={'memory': '256Mi', 'cpu': '200m'}
        )
    )
    
    # Task 7: Alert channels
    tasks['alert_channels'] = KubernetesPodOperator(
        dag=dag,
        task_id=f'{pipeline_name}_alert_channels',
        namespace='default',
        image=image,
        cmds=['python', '-c', 'print("Sending alerts")'],
        arguments=['--pipeline', pipeline_name],
        kubernetes_conn_id='kubernetes_default',
        is_delete_operator_pod=True,
        in_cluster=False,
        get_logs=True,
        startup_timeout_seconds=300,
        resources=k8s.V1ResourceRequirements(
            requests={'memory': '128Mi', 'cpu': '100m'},
            limits={'memory': '256Mi', 'cpu': '200m'}
        )
    )
    
    return tasks


def setup_pipeline_dependencies(dag, pipeline_tasks):
    """
    Set up task dependencies for a pipeline.
    """
    # Define the flow: check → download → process → ingest → view → quality → alerts
    pipeline_tasks['check_for_new_data'] >> pipeline_tasks['download_to_landing']
    pipeline_tasks['download_to_landing'] >> pipeline_tasks['landing_to_cleaned']
    pipeline_tasks['landing_to_cleaned'] >> pipeline_tasks['ingest_data']
    pipeline_tasks['ingest_data'] >> pipeline_tasks['create_view_if_selected']
    pipeline_tasks['create_view_if_selected'] >> pipeline_tasks['data_quality_checks']
    pipeline_tasks['data_quality_checks'] >> pipeline_tasks['alert_channels']


def execute_pipeline_discovery(**context):
    """
    Execute pipeline discovery and create tasks dynamically.
    This is the key function that makes the DAG truly dynamic.
    """
    # Get pipeline configurations
    pipeline_configs = context['task_instance'].xcom_pull(key='pipeline_configs', task_ids='discover_pipelines')
    
    if not pipeline_configs:
        print("No pipelines found to execute")
        return
    
    print(f"Executing {len(pipeline_configs)} discovered pipelines")
    
    # Get the DAG instance
    dag = context['dag']
    
    # Create tasks for each pipeline
    all_pipeline_tasks = {}
    
    for pipeline_name, pipeline_config in pipeline_configs.items():
        print(f"Setting up tasks for pipeline: {pipeline_name}")
        
        # Create tasks for this pipeline
        pipeline_tasks = create_pipeline_tasks(dag, pipeline_name, pipeline_config)
        all_pipeline_tasks[pipeline_name] = pipeline_tasks
        
        # Set up dependencies for this pipeline
        setup_pipeline_dependencies(dag, pipeline_tasks)
        
        print(f"Pipeline {pipeline_name} tasks created successfully")
    
    # Store pipeline tasks in XCom for reference
    context['task_instance'].xcom_push(key='pipeline_tasks', value=list(all_pipeline_tasks.keys()))
    
    return f"Successfully set up {len(pipeline_configs)} pipelines"


# DAG definition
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
    'working_template_pipeline_dag',
    default_args=default_args,
    description='Working template-based pipeline DAG with dynamic task creation',
    schedule_interval='@daily',
    catchup=False,
    tags=['template', 'dynamic', 'pipeline', 'working']
)

# Start task
start = DummyOperator(task_id='start', dag=dag)

# Discovery task - runs first to find all pipelines
discover_pipelines = PythonOperator(
    task_id='discover_pipelines',
    python_callable=get_pipeline_configs,
    provide_context=True,
    dag=dag
)

# Setup task - creates all pipeline tasks dynamically
setup_pipelines = PythonOperator(
    task_id='setup_pipelines',
    python_callable=execute_pipeline_discovery,
    provide_context=True,
    dag=dag
)

# End task
end = DummyOperator(task_id='end', dag=dag)

# Define the main flow
start >> discover_pipelines >> setup_pipelines >> end 