#!/bin/bash

# ClickHouse Load Testing Script
# This script automates the setup and execution of ClickHouse load tests

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if ClickHouse is running
check_clickhouse() {
    if curl -s http://localhost:8123/ping >/dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# Function to wait for ClickHouse to be ready
wait_for_clickhouse() {
    print_status "Waiting for ClickHouse to be ready..."
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if check_clickhouse; then
            print_success "ClickHouse is ready!"
            return 0
        fi
        
        print_status "Attempt $attempt/$max_attempts - ClickHouse not ready yet..."
        sleep 2
        ((attempt++))
    done
    
    print_error "ClickHouse failed to start within $max_attempts attempts"
    return 1
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  start              Start ClickHouse cluster"
    echo "  stop               Stop ClickHouse cluster"
    echo "  restart            Restart ClickHouse cluster"
    echo "  status             Check ClickHouse status"
    echo "  install            Install Python dependencies"
    echo "  basic-test         Run basic load test"
    echo "  advanced-test      Run advanced load test with setup"
    echo "  setup-env          Set up test environment only"
    echo "  clean              Clean up containers and volumes"
    echo ""
    echo "Load Test Options:"
    echo "  --concurrency N    Number of concurrent workers (default: 10)"
    echo "  --duration N       Test duration in seconds (default: 60)"
    echo "  --sql-dir DIR      Directory with SQL files (default: sql)"
    echo "  --output FILE      Save results to JSON file"
    echo "  --verbose          Enable verbose logging"
    echo "  --patterns PAT     Query patterns (mixed, select_only, write_only, system_only)"
    echo ""
    echo "Examples:"
    echo "  $0 start"
    echo "  $0 basic-test --concurrency 50 --duration 120"
    echo "  $0 advanced-test --setup --concurrency 20 --duration 300"
    echo "  $0 advanced-test --patterns select_only write_only --concurrency 15"
}

# Function to start ClickHouse
start_clickhouse() {
    print_status "Starting ClickHouse cluster..."
    
    if ! command_exists docker; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command_exists docker-compose; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    docker-compose up -d
    
    if wait_for_clickhouse; then
        print_success "ClickHouse cluster started successfully!"
        print_status "Access ClickHouse at:"
        echo "  - Native TCP: localhost:9000"
        echo "  - HTTP: http://localhost:8123"
    else
        print_error "Failed to start ClickHouse cluster"
        exit 1
    fi
}

# Function to stop ClickHouse
stop_clickhouse() {
    print_status "Stopping ClickHouse cluster..."
    docker-compose down
    print_success "ClickHouse cluster stopped"
}

# Function to restart ClickHouse
restart_clickhouse() {
    print_status "Restarting ClickHouse cluster..."
    stop_clickhouse
    sleep 2
    start_clickhouse
}

# Function to check ClickHouse status
check_status() {
    print_status "Checking ClickHouse status..."
    
    if check_clickhouse; then
        print_success "ClickHouse is running"
        echo "  - HTTP endpoint: http://localhost:8123"
        echo "  - Native TCP: localhost:9000"
    else
        print_warning "ClickHouse is not running"
    fi
    
    echo ""
    print_status "Docker containers:"
    docker-compose ps
}

# Function to install dependencies
install_dependencies() {
    print_status "Installing Python dependencies..."
    
    if ! command_exists python3; then
        print_error "Python 3 is not installed. Please install Python 3 first."
        exit 1
    fi
    
    if ! command_exists pip3; then
        print_error "pip3 is not installed. Please install pip3 first."
        exit 1
    fi
    
    pip3 install -r requirements.txt
    print_success "Dependencies installed successfully"
}

# Function to run basic load test
run_basic_test() {
    print_status "Running basic load test..."
    
    if ! check_clickhouse; then
        print_error "ClickHouse is not running. Please start it first with: $0 start"
        exit 1
    fi
    
    # Parse arguments
    local concurrency=10
    local duration=60
    local sql_dir="sql"
    local output=""
    local verbose=""
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --concurrency)
                concurrency="$2"
                shift 2
                ;;
            --duration)
                duration="$2"
                shift 2
                ;;
            --sql-dir)
                sql_dir="$2"
                shift 2
                ;;
            --output)
                output="--output $2"
                shift 2
                ;;
            --verbose)
                verbose="--verbose"
                shift
                ;;
            *)
                print_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
        esac
    done
    
    print_status "Test parameters:"
    echo "  - Concurrency: $concurrency"
    echo "  - Duration: $duration seconds"
    echo "  - SQL directory: $sql_dir"
    
    python3 load_test.py --concurrency "$concurrency" --duration "$duration" --sql-dir "$sql_dir" $output $verbose
}

# Function to run advanced load test
run_advanced_test() {
    print_status "Running advanced load test..."
    
    if ! check_clickhouse; then
        print_error "ClickHouse is not running. Please start it first with: $0 start"
        exit 1
    fi
    
    # Parse arguments
    local concurrency=10
    local duration=60
    local sql_dir="sql"
    local output=""
    local verbose=""
    local setup=""
    local patterns="mixed"
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --concurrency)
                concurrency="$2"
                shift 2
                ;;
            --duration)
                duration="$2"
                shift 2
                ;;
            --sql-dir)
                sql_dir="$2"
                shift 2
                ;;
            --output)
                output="--output $2"
                shift 2
                ;;
            --verbose)
                verbose="--verbose"
                shift
                ;;
            --setup)
                setup="--setup"
                shift
                ;;
            --patterns)
                patterns="$2"
                shift 2
                ;;
            *)
                print_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
        esac
    done
    
    print_status "Test parameters:"
    echo "  - Concurrency: $concurrency"
    echo "  - Duration: $duration seconds"
    echo "  - SQL directory: $sql_dir"
    echo "  - Patterns: $patterns"
    if [[ -n "$setup" ]]; then
        echo "  - Setup: Enabled"
    fi
    
    python3 advanced_load_test.py --concurrency "$concurrency" --duration "$duration" --sql-dir "$sql_dir" --patterns $patterns $setup $output $verbose
}

# Function to set up test environment only
setup_environment() {
    print_status "Setting up test environment..."
    
    if ! check_clickhouse; then
        print_error "ClickHouse is not running. Please start it first with: $0 start"
        exit 1
    fi
    
    python3 advanced_load_test.py --setup --concurrency 1 --duration 1 --sql-dir sql
    print_success "Test environment setup completed"
}

# Function to clean up
clean_up() {
    print_status "Cleaning up ClickHouse cluster and volumes..."
    docker-compose down -v
    print_success "Cleanup completed"
}

# Main script logic
case "${1:-}" in
    start)
        start_clickhouse
        ;;
    stop)
        stop_clickhouse
        ;;
    restart)
        restart_clickhouse
        ;;
    status)
        check_status
        ;;
    install)
        install_dependencies
        ;;
    basic-test)
        shift
        run_basic_test "$@"
        ;;
    advanced-test)
        shift
        run_advanced_test "$@"
        ;;
    setup-env)
        setup_environment
        ;;
    clean)
        clean_up
        ;;
    help|--help|-h)
        show_usage
        ;;
    "")
        print_error "No command specified"
        show_usage
        exit 1
        ;;
    *)
        print_error "Unknown command: $1"
        show_usage
        exit 1
        ;;
esac 