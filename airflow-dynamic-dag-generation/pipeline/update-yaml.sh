#!/bin/bash

# Script to update pipeline YAML files with new image names
# Usage: ./update-yaml.sh [pipeline_name] [image_name] [yaml_file]

set -e

PIPELINE_NAME=${1:-""}
IMAGE_NAME=${2:-""}
YAML_FILE=${3:-""}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${GREEN}[UPDATE]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Function to update YAML file
update_yaml() {
    local pipeline_name="$1"
    local image_name="$2"
    local yaml_file="$3"
    
    if [ -z "$yaml_file" ]; then
        yaml_file="${pipeline_name}/${pipeline_name}.yaml"
    fi
    
    if [ ! -f "$yaml_file" ]; then
        print_error "YAML file not found: $yaml_file"
        return 1
    fi
    
    print_status "Updating $yaml_file with image: $image_name"
    
    # Create backup
    cp "$yaml_file" "${yaml_file}.backup"
    
    # Update the image line
    if sed -i "s|image: \".*\"|image: \"$image_name\"|" "$yaml_file"; then
        print_status "✅ YAML file updated successfully!"
        print_status "Backup created at: ${yaml_file}.backup"
        
        # Show the change
        echo ""
        print_status "Updated image line:"
        grep "image:" "$yaml_file"
        
        return 0
    else
        print_error "Failed to update YAML file"
        # Restore backup
        mv "${yaml_file}.backup" "$yaml_file"
        return 1
    fi
}

# Main execution
main() {
    if [ -z "$PIPELINE_NAME" ] || [ -z "$IMAGE_NAME" ]; then
        echo "Usage: $0 <pipeline_name> <image_name> [yaml_file]"
        echo ""
        echo "Examples:"
        echo "  $0 pipelin2 my-registry/pipelin2-feature-branch:latest"
        echo "  $0 pipeline1 my-registry/pipeline1-main:latest pipeline1/custom.yaml"
        echo ""
        echo "If yaml_file is not specified, defaults to <pipeline_name>/<pipeline_name>.yaml"
        exit 1
    fi
    
    print_status "Updating YAML for pipeline: $PIPELINE_NAME"
    print_status "New image: $IMAGE_NAME"
    
    if update_yaml "$PIPELINE_NAME" "$IMAGE_NAME" "$YAML_FILE"; then
        print_status "🎉 YAML update completed successfully!"
    else
        print_error "YAML update failed!"
        exit 1
    fi
}

# Run main function
main "$@" 