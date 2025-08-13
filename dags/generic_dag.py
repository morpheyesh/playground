"""
Generic DAG that dynamically generates tasks based on YAML configurations in pipeline directories.
Each pipeline directory should contain a YAML file with pipeline settings including image and other configurations.
"""

import os
import yaml
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.kubernetes_pod import KubernetesPodOperator
from airflow.operators.dummy import DummyOperator
from airflow.models import Variable
from kubernetes.client import models as k8s


def load_pipeline_configs():
    """
    Load pipeline configurations from YAML files in the pipeline directory.
    Returns a dictionary of pipeline configurations.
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
                # Use the first YAML file found
                yaml_file = yaml_files[0]
                yaml_path = os.path.join(pipeline_path, yaml_file)
                
                try:
                    with open(yaml_path, 'r') as file:
                        config = yaml.safe_load(file)
                        
                    # Extract pipeline name from config
                    if config and 'pipeline' in config and 'name' in config['pipeline']:
                        pipeline_name_from_yaml = config['pipeline']['name']
                        pipeline_configs[pipeline_name_from_yaml] = config
                        print(f"Loaded pipeline config: {pipeline_name_from_yaml}")
                    else:
                        print(f"Invalid YAML structure in {yaml_path}")
                        
                except Exception as e:
                    print(f"Error loading YAML from {yaml_path}: {e}")
    
    return pipeline_configs


def create_pipeline_tasks(dag, pipeline_name, pipeline_config):
    """
    Create tasks for a specific pipeline based on its configuration.
    """
    # Get image from config, with fallback
    image = pipeline_config.get('image', 'default-image:latest')
    
    # Define task configurations
    task_configs = {
        'check_for_new_data': {
            'task_id': f'{pipeline_name}_check_for_new_data',
            'image': image,
            'cmds': ['python', '-c', 'print("Checking for new data")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'download_to_landing': {
            'task_id': f'{pipeline_name}_download_to_landing',
            'image': image,
            'cmds': ['python', '-c', 'print("Downloading to landing")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'landing_to_cleaned': {
            'task_id': f'{pipeline_name}_landing_to_cleaned',
            'image': image,
            'cmds': ['python', '-c', 'print("Processing landing to cleaned")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'ingest_data': {
            'task_id': f'{pipeline_name}_ingest_data',
            'image': image,
            'cmds': ['python', '-c', 'print("Ingesting data")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'create_view_if_selected': {
            'task_id': f'{pipeline_name}_create_view_if_selected',
            'image': image,
            'cmds': ['python', '-c', 'print("Creating view if selected")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'data_quality_checks': {
            'task_id': f'{pipeline_name}_data_quality_checks',
            'image': image,
            'cmds': ['python', '-c', 'print("Running data quality checks")'],
            'arguments': ['--pipeline', pipeline_name]
        },
        'alert_channels': {
            'task_id': f'{pipeline_name}_alert_channels',
            'image': image,
            'cmds': ['python', '-c', 'print("Sending alerts")'],
            'arguments': ['--pipeline', pipeline_name]
        }
    }
    
    # Create tasks
    tasks = {}
    for task_name, config in task_configs.items():
        tasks[task_name] = KubernetesPodOperator(
            dag=dag,
            namespace='default',
            **config,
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
    
    return tasks


def create_pipeline_dag(pipeline_name, pipeline_config):
    """
    Create a DAG for a specific pipeline.
    """
    # Get schedule from config, with fallback to daily
    schedule_interval = pipeline_config.get('schedule', '@daily')
    
    # DAG default arguments
    default_args = {
        'owner': 'airflow',
        'depends_on_past': False,
        'start_date': datetime(2024, 1, 1),
        'email_on_failure': False,
        'email_on_retry': False,
        'retries': 1,
        'retry_delay': timedelta(minutes=5),
    }
    
    # Create DAG
    dag = DAG(
        dag_id=f'pipeline_{pipeline_name}',
        default_args=default_args,
        description=f'Dynamic pipeline for {pipeline_name}',
        schedule_interval=schedule_interval,
        catchup=False,
        tags=['dynamic', 'pipeline', pipeline_name]
    )
    
    # Create tasks for this pipeline
    tasks = create_pipeline_tasks(dag, pipeline_name, pipeline_config)
    
    # Define task dependencies
    tasks['check_for_new_data'] >> tasks['download_to_landing']
    tasks['download_to_landing'] >> tasks['landing_to_cleaned']
    tasks['landing_to_cleaned'] >> tasks['ingest_data']
    tasks['ingest_data'] >> tasks['create_view_if_selected']
    tasks['create_view_if_selected'] >> tasks['data_quality_checks']
    tasks['data_quality_checks'] >> tasks['alert_channels']
    
    return dag


# Load pipeline configurations
pipeline_configs = load_pipeline_configs()

# Create DAGs for each pipeline
for pipeline_name, pipeline_config in pipeline_configs.items():
    # Create the DAG and assign it to a global variable so Airflow can discover it
    globals()[f'pipeline_{pipeline_name}'] = create_pipeline_dag(pipeline_name, pipeline_config)

# If no pipelines found, create a dummy DAG to avoid Airflow errors
if not pipeline_configs:
    default_args = {
        'owner': 'airflow',
        'depends_on_past': False,
        'start_date': datetime(2024, 1, 1),
        'email_on_failure': False,
        'email_on_retry': False,
        'retries': 1,
        'retry_delay': timedelta(minutes=5),
    }
    
    dummy_dag = DAG(
        dag_id='no_pipelines_found',
        default_args=default_args,
        description='Dummy DAG when no pipeline configurations are found',
        schedule_interval=None,
        catchup=False,
        tags=['dummy', 'no-pipelines']
    )
    
    dummy_task = DummyOperator(
        task_id='no_pipelines',
        dag=dummy_dag
    )
    
    globals()['no_pipelines_found'] = dummy_dag
