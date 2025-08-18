#!/bin/bash

# CI/CD Pipeline Image Builder
# Designed for automated builds from feature branches
# Usage: ./build-ci.sh [pipeline_name] [branch_name] [registry] [--push]

set -e

# Default values
PIPELINE_NAME=${1:-"generic-pipeline"}
BRANCH_NAME=${2:-$(git branch --show-current 2>/dev/null || echo "main")}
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
    echo -e "${GREEN}[CI/CD]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}  CI/CD Pipeline Builder${NC}"
    echo -e "${BLUE}================================${NC}"
}

# Function to sanitize branch name for Docker tag
sanitize_branch_name() {
    local branch="$1"
    # Replace invalid characters with hyphens
    echo "$branch" | sed 's/[^a-zA-Z0-9._-]/-/g' | sed 's/--*/-/g' | sed 's/^-//' | sed 's/-$//'
}

# Function to build image with branch-based naming
build_image() {
    local pipeline_name="$1"
    local branch_name="$2"
    local registry="$3"
    
    # Create branch-specific image name
    local sanitized_branch=$(sanitize_branch_name "$branch_name")
    local image_name="${pipeline_name}-${sanitized_branch}"
    local image_tag="latest"
    
    print_status "Building image: ${registry}/${image_name}:${image_tag}"
    print_status "Branch: ${branch_name}"
    print_status "Pipeline: ${pipeline_name}"
    
    # Build using the generic Dockerfile (contains all pipelines)
    docker build -t "${registry}/${image_name}:${image_tag}" .
    
    if [ $? -eq 0 ]; then
        print_status "✅ Image built successfully!"
        echo "${registry}/${image_name}:${image_tag}" > .last_built_image
        return 0
    else
        print_error "❌ Image build failed!"
        return 1
    fi
}

# Function to push image
push_image() {
    local pipeline_name="$1"
    local branch_name="$2"
    local registry="$3"
    
    local sanitized_branch=$(sanitize_branch_name "$branch_name")
    local image_name="${pipeline_name}-${sanitized_branch}"
    local image_tag="latest"
    
    print_status "Pushing image: ${registry}/${image_name}:${image_tag}"
    
    docker push "${registry}/${image_name}:${image_tag}"
    
    if [ $? -eq 0 ]; then
        print_status "✅ Image pushed successfully!"
        return 0
    else
        print_error "❌ Image push failed!"
        return 1
    fi
}

# Function to generate YAML update command
generate_yaml_update() {
    local pipeline_name="$1"
    local branch_name="$2"
    local registry="$3"
    
    local sanitized_branch=$(sanitize_branch_name "$branch_name")
    local image_name="${pipeline_name}-${sanitized_branch}"
    local image_tag="latest"
    
    echo ""
    print_status "📝 To update your pipeline YAML, change the image to:"
    echo "  image: \"${registry}/${image_name}:${image_tag}\""
    echo ""
    print_status "Or run this command to update automatically:"
    echo "  sed -i 's|image: \".*\"|image: \"${registry}/${image_name}:${image_tag}\"|' ${pipeline_name}/${pipeline_name}.yaml"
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
    
    # Check if we're in a git repository
    if [ ! -d ".git" ]; then
        print_warning "Not in a git repository, using 'main' as branch name"
        BRANCH_NAME="main"
    fi
    
    echo ""
    print_status "Build configuration:"
    echo "  Pipeline: $PIPELINE_NAME"
    echo "  Branch: $BRANCH_NAME"
    echo "  Registry: $REGISTRY"
    echo "  Push after build: $([ "$PUSH_IMAGE" = "--push" ] && echo "Yes" || echo "No")"
    echo ""
    
    # Build the image
    if build_image "$PIPELINE_NAME" "$BRANCH_NAME" "$REGISTRY"; then
        # Show image information
        local sanitized_branch=$(sanitize_branch_name "$BRANCH_NAME")
        local image_name="${PIPELINE_NAME}-${sanitized_branch}"
        
        echo ""
        print_status "Image details:"
        echo "  Repository: ${REGISTRY}/${image_name}"
        echo "  Tag: latest"
        echo "  Size: $(docker images ${REGISTRY}/${image_name}:latest --format "table {{.Size}}" | tail -n 1)"
        
        # Show available pipelines in the image
        echo ""
        print_status "Available pipelines in the image:"
        docker run --rm "${REGISTRY}/${image_name}:latest" ls -la /app/ | grep -E "^d.*pipeline" || echo "No pipeline directories found"
        
        # Push image if requested
        if [ "$PUSH_IMAGE" = "--push" ]; then
            echo ""
            if push_image "$PIPELINE_NAME" "$BRANCH_NAME" "$REGISTRY"; then
                print_status "🎉 Build and push completed successfully!"
            else
                print_error "Build succeeded but push failed!"
                exit 1
            fi
        else
            echo ""
            print_status "🎉 Build completed successfully!"
            print_status "To push the image, run:"
            echo "  docker push ${REGISTRY}/${image_name}:latest"
        fi
        
        # Generate YAML update instructions
        generate_yaml_update "$PIPELINE_NAME" "$BRANCH_NAME" "$REGISTRY"
        
        echo ""
        print_status "To run the container:"
        echo "  docker run -it ${REGISTRY}/${image_name}:latest"
        
    else
        print_error "Build failed!"
        exit 1
    fi
}

# Run main function
main "$@" 