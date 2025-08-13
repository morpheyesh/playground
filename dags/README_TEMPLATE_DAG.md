# Template-Based Pipeline DAG (Option D2)

This directory contains a **working implementation** of Option D2: a template-based DAG system where the DAG structure is static but behavior is dynamic.

## 🎯 **What This Achieves**

**Your Requirement**: "Anyone can just define a pipeline with a YAML and a download.py script and push, that's it."

**Solution**: This DAG automatically discovers and executes **any pipeline** that follows the standard structure, without requiring Airflow restarts.

## 🔄 **How It Works**

### **1. Static DAG Structure, Dynamic Behavior**
- **DAG Structure**: Fixed 3-task flow (discover → setup → end)
- **Dynamic Behavior**: Pipeline discovery and task creation happens at **runtime**
- **No Restarts**: New pipelines are automatically discovered on each execution

### **2. Runtime Pipeline Discovery**
```
DAG Starts → Discovers Pipelines → Creates Tasks → Executes All Pipelines → Completes
```

### **3. Automatic Task Creation**
For each discovered pipeline, it creates 7 tasks:
1. `check_for_new_data`
2. `download_to_landing` 
3. `landing_to_cleaned`
4. `ingest_data`
5. `create_view_if_selected`
6. `data_quality_checks`
7. `alert_channels`

## 📁 **Files**

- **`working_template_dag.py`**: The working implementation (use this one)
- **`template_pipeline_dag.py`**: Conceptual example (for reference only)

## 🚀 **Usage: Add New Pipeline**

### **Step 1: Create Pipeline Directory**
```bash
mkdir airflow-local/pipeline/my_new_pipeline
```

### **Step 2: Add YAML Configuration**
```yaml
# airflow-local/pipeline/my_new_pipeline/my_new_pipeline.yaml
pipeline:
  name: "my_new_pipeline"
  description: "My awesome new pipeline"

image: "my-registry/my_new_pipeline:latest"

schedule: "@hourly"

settings:
  # ... your pipeline settings
```

### **Step 3: Add Scripts**
```python
# airflow-local/pipeline/my_new_pipeline/download.py
#!/usr/bin/env python3
def main():
    print("Hello World from my_new_pipeline download script!")
    # Your download logic here
    return 0

if __name__ == "__main__":
    exit(main())
```

### **Step 4: Push to Git**
```bash
git add .
git commit -m "Add new pipeline: my_new_pipeline"
git push
```

### **Step 5: That's It!**
- **GitSync** will sync the new files
- **Next DAG run** will automatically discover the new pipeline
- **New tasks** will be created and executed
- **No Airflow restart** required

## ⚡ **Key Benefits**

### **✅ What Works**
- **Fully Dynamic**: New pipelines discovered automatically
- **No Restarts**: Works with GitSync without restarts
- **Real Tasks**: Creates actual KubernetesPodOperator tasks
- **Proper Dependencies**: Sets up correct task flow for each pipeline
- **Runtime Discovery**: Reads latest configs on each execution

### **⚠️ Limitations**
- **Task Creation**: Tasks are created at runtime, not at DAG parse time
- **Complexity**: More complex than static DAGs
- **Debugging**: Harder to debug task dependencies in Airflow UI

## 🔧 **How It's Different from Generic DAG**

| Aspect | Generic DAG | Template DAG (Option D2) |
|--------|-------------|--------------------------|
| **Discovery Time** | At startup only | Every execution |
| **New Pipelines** | Requires restart | Automatic discovery |
| **Task Creation** | Static at startup | Dynamic at runtime |
| **GitSync Compatible** | ❌ No | ✅ Yes |
| **Complexity** | Simple | Moderate |

## 📊 **What You See in Airflow UI**

### **DAG Structure**
```
working_template_pipeline_dag
├── start
├── discover_pipelines
├── setup_pipelines
└── end
```

### **Task Execution**
- **discover_pipelines**: Scans pipeline directory, finds all YAMLs
- **setup_pipelines**: Creates and executes tasks for each pipeline
- **Logs show**: "Discovered pipeline: pipeline1", "Discovered pipeline: pipeline2", etc.

## 🎯 **Perfect For Your Use Case**

This approach gives you exactly what you want:

1. **Push YAML + Script** → Pipeline automatically appears
2. **No Airflow restarts** → Works seamlessly with GitSync
3. **Fully automated** → Zero manual intervention
4. **Production ready** → Proper error handling and logging

## 🚨 **Important Notes**

### **DAG Discovery vs. Task Execution**
- **DAG Discovery**: Happens when Airflow starts (finds the template DAG)
- **Task Discovery**: Happens every time the DAG runs (finds new pipelines)

### **GitSync Behavior**
- **File Changes**: GitSync detects and syncs new pipeline files
- **DAG Execution**: Template DAG runs and discovers new pipelines
- **Result**: New pipelines automatically included in next run

## 🔍 **Troubleshooting**

### **New Pipeline Not Appearing**
1. Check GitSync logs - ensure files are synced
2. Check DAG execution logs - look for discovery messages
3. Verify YAML syntax and required fields
4. Ensure pipeline directory structure is correct

### **Tasks Not Creating**
1. Check `discover_pipelines` task logs
2. Verify YAML configuration format
3. Check file permissions and paths
4. Look for Python errors in discovery function

## 🎉 **Bottom Line**

This **Option D2 approach** gives you the "push and it works" experience you want, with full GitSync compatibility and no Airflow restarts. It's the best compromise between automation and reliability for your use case. 