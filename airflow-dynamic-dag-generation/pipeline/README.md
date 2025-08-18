# Generic Pipeline DAG System

This directory contains pipeline configurations that are automatically discovered and processed by the `generic_dag.py` DAG file.

## How It Works

The `generic_dag.py` file automatically:
1. Scans the `pipeline/` directory for subdirectories
2. Reads YAML configuration files from each pipeline subdirectory
3. Dynamically creates Airflow DAGs with the following 7 stages:
   - **check_for_new_data**: Check if new data is available
   - **download_to_landing**: Download data to landing zone
   - **landing_to_cleaned**: Process and clean data
   - **ingest_data**: Load data into target system
   - **create_view_if_selected**: Create view if selected in configuration
   - **data_quality_checks**: Validate data quality
   - **alert_channels**: Send notifications and alerts

## Pipeline Directory Structure

```
pipeline/
├── pipeline1/
│   └── pipeline1.yaml
├── pipelin2/
│   └── pipelin2.yaml
└── README.md
```

## YAML Configuration Format

Each pipeline must have a YAML file with the following structure:

```yaml
pipeline:
  name: "pipeline_name"  # Required: This will be used as the DAG ID
  description: "Pipeline description"
  version: "1.0.0"

image: "your-registry/pipeline-image:tag"  # Required: Docker image for Kubernetes pods

# DAG schedule configuration
schedule: "@daily"  # Optional: DAG schedule (defaults to @daily if not specified)

settings:
  # Pipeline-specific settings
  data_source: "external_api"
  landing_zone: "/data/landing/pipeline_name"
  cleaned_zone: "/data/cleaned/pipeline_name"
  target_database: "analytics_db"
  target_table: "pipeline_data"
  
  # View creation settings
  create_view: true  # Whether to create a view
  view_name: "pipeline_summary_view"  # Name of the view to create
  view_query: "SELECT * FROM pipeline_data WHERE created_date >= CURRENT_DATE - INTERVAL '7 days'"  # SQL query for the view
  
  # Data quality settings
  data_quality:
    min_rows: 100
    required_columns: ["id", "timestamp", "value"]
    null_threshold: 0.1
    
  # Alert settings
  alerts:
    email: ["admin@company.com"]
    slack_channel: "#data-alerts"
    webhook_url: "https://hooks.slack.com/services/xxx/yyy/zzz"
```

## Required Fields

- **`pipeline.name`**: Must be present and will be used as the DAG ID
- **`image`**: Docker image to use for all Kubernetes pod tasks

## Optional Fields

- **`schedule`**: DAG schedule interval (defaults to `@daily` if not specified)

### Supported Schedule Formats

The `schedule` field supports various Airflow schedule formats:

- **Cron expressions**: `"0 0 * * *"` (daily at midnight)
- **Preset values**: `"@hourly"`, `"@daily"`, `"@weekly"`, `"@monthly"`
- **Timedelta**: `"timedelta(hours=2)"` (every 2 hours)
- **None**: `null` or omit for manual trigger only

## Generated DAGs

For each pipeline configuration, a DAG will be created with the ID `pipeline_{pipeline_name}`. For example:
- `pipeline_pipeline1` for the pipeline1 configuration
- `pipeline_pipelin2` for the pipelin2 configuration

## Task Dependencies

The tasks are executed in the following order:
```
check_for_new_data → download_to_landing → landing_to_cleaned → ingest_data → create_view_if_selected → data_quality_checks → alert_channels
```

## Kubernetes Configuration

All tasks use `KubernetesPodOperator` with:
- Configurable Docker images per pipeline
- Resource limits (128Mi-256Mi memory, 100m-200m CPU)
- 5-minute startup timeout
- Automatic pod cleanup after completion

## Adding New Pipelines

To add a new pipeline:

1. Create a new subdirectory in `pipeline/`
2. Add a YAML file with the required configuration
3. Ensure the `pipeline.name` field is set
4. Restart Airflow or reload DAGs

The new pipeline will be automatically discovered and a DAG will be created for it.

## Troubleshooting

- If no pipelines are found, a dummy DAG called `no_pipelines_found` will be created
- Check Airflow logs for any YAML parsing errors
- Ensure YAML files have valid syntax and required fields
- Verify that the pipeline directory structure is correct 