#!/bin/bash

# Advanced pipeline image build script
# Usage: ./build-pipeline.sh [pipeline_name] [tag] [registry] [--push]

set -e

# Default values
PIPELINE_NAME=${1:-"generic-pipeline"}
TAG=${2:-"latest"}
REGISTRY=${3:-"localhost:5000"}
PUSH_IMAGE=${4:-""}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}  Pipeline Image Builder${NC}"
    echo -e "${BLUE}================================${NC}"
}

# Function to validate pipeline configuration
validate_pipeline() {
    local pipeline_dir="$1"
    
    if [ ! -d "$pipeline_dir" ]; then
        print_error "Pipeline directory not found: $pipeline_dir"
        return 1
    fi
    
    # Check for YAML configuration
    local yaml_files=($(find "$pipeline_dir" -name "*.yaml" -o -name "*.yml"))
    if [ ${#yaml_files[@]} -eq 0 ]; then
        print_warning "No YAML configuration files found in $pipeline_dir"
    else
        print_status "Found YAML configuration: ${yaml_files[0]}"
    fi
    
    # Check for Python scripts
    local py_files=($(find "$pipeline_dir" -name "*.py"))
    if [ ${#py_files[@]} -eq 0 ]; then
        print_warning "No Python scripts found in $pipeline_dir"
    else
        print_status "Found Python scripts: ${#py_files[@]} files"
    fi
    
    return 0
}

# Function to build image
build_image() {
    local image_name="$1"
    local tag="$2"
    local registry="$3"
    
    print_status "Building Docker image: ${registry}/${image_name}:${tag}"
    
    # Build the image
    docker build -t "${registry}/${image_name}:${tag}" .
    
    if [ $? -eq 0 ]; then
        print_status "✅ Image built successfully!"
        return 0
    else
        print_error "❌ Image build failed!"
        return 1
    fi
}

# Function to push image
push_image() {
    local image_name="$1"
    local tag="$2"
    local registry="$3"
    
    print_status "Pushing image to registry: ${registry}/${image_name}:${tag}"
    
    docker push "${registry}/${image_name}:${tag}"
    
    if [ $? -eq 0 ]; then
        print_status "✅ Image pushed successfully!"
        return 0
    else
        print_error "❌ Image push failed!"
        return 1
    fi
}

# Function to show image info
show_image_info() {
    local image_name="$1"
    local tag="$2"
    local registry="$3"
    
    echo ""
    print_status "Image details:"
    echo "  Repository: ${registry}/${image_name}"
    echo "  Tag: ${tag}"
    echo "  Size: $(docker images ${registry}/${image_name}:${tag} --format "table {{.Size}}" | tail -n 1)"
    
    # Show available pipelines in the image
    echo ""
    print_status "Available pipelines in the image:"
    docker run --rm "${registry}/${image_name}:${tag}" ls -la /app/ | grep -E "^d.*pipeline" || echo "No pipeline directories found"
}

# Main execution
main() {
    print_header
    echo ""
    
    # Check if Docker is running
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running or not accessible"
        exit 1
    fi
    
    # Validate pipeline directory if it exists
    if [ -d "$PIPELINE_NAME" ]; then
        print_status "Validating pipeline: $PIPELINE_NAME"
        validate_pipeline "$PIPELINE_NAME"
    else
        print_warning "Pipeline directory '$PIPELINE_NAME' not found, building generic image"
    fi
    
    echo ""
    print_status "Build configuration:"
    echo "  Pipeline: $PIPELINE_NAME"
    echo "  Tag: $TAG"
    echo "  Registry: $REGISTRY"
    echo "  Push after build: $([ "$PUSH_IMAGE" = "--push" ] && echo "Yes" || echo "No")"
    echo ""
    
    # Build the image
    if build_image "$PIPELINE_NAME" "$TAG" "$REGISTRY"; then
        # Show image information
        show_image_info "$PIPELINE_NAME" "$TAG" "$REGISTRY"
        
        # Push image if requested
        if [ "$PUSH_IMAGE" = "--push" ]; then
            echo ""
            if push_image "$PIPELINE_NAME" "$TAG" "$REGISTRY"; then
                print_status "🎉 Build and push completed successfully!"
            else
                print_error "Build succeeded but push failed!"
                exit 1
            fi
        else
            echo ""
            print_status "🎉 Build completed successfully!"
            print_status "To push the image, run:"
            echo "  docker push ${REGISTRY}/${PIPELINE_NAME}:${TAG}"
        fi
        
        echo ""
        print_status "To run the container:"
        echo "  docker run -it ${REGISTRY}/${PIPELINE_NAME}:${TAG}"
        
    else
        print_error "Build failed!"
        exit 1
    fi
}

# Run main function
main "$@" 