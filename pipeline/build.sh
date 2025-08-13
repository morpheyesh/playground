#!/bin/bash

# Generic pipeline image build script
# Usage: ./build.sh [pipeline_name] [tag] [registry]

set -e

# Default values
PIPELINE_NAME=${1:-"generic-pipeline"}
TAG=${2:-"latest"}
REGISTRY=${3:-"localhost:5000"}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Building pipeline image: ${PIPELINE_NAME}:${TAG}${NC}"
echo -e "${YELLOW}Registry: ${REGISTRY}${NC}"
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}Error: Docker is not running or not accessible${NC}"
    exit 1
fi

# Build the image
echo -e "${YELLOW}Building Docker image...${NC}"
docker build -t ${REGISTRY}/${PIPELINE_NAME}:${TAG} .

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Image built successfully!${NC}"
    echo ""
    echo -e "${GREEN}Image details:${NC}"
    echo "  Repository: ${REGISTRY}/${PIPELINE_NAME}"
    echo "  Tag: ${TAG}"
    echo "  Size: $(docker images ${REGISTRY}/${PIPELINE_NAME}:${TAG} --format "table {{.Size}}" | tail -n 1)"
    echo ""
    
    # Show available pipelines in the image
    echo -e "${YELLOW}Available pipelines in the image:${NC}"
    docker run --rm ${REGISTRY}/${PIPELINE_NAME}:${TAG} ls -la /app/ | grep -E "^d.*pipeline" || echo "No pipeline directories found"
    
    echo ""
    echo -e "${GREEN}To push to registry:${NC}"
    echo "  docker push ${REGISTRY}/${PIPELINE_NAME}:${TAG}"
    echo ""
    echo -e "${GREEN}To run the container:${NC}"
    echo "  docker run -it ${REGISTRY}/${PIPELINE_NAME}:${TAG}"
    
else
    echo -e "${RED}❌ Image build failed!${NC}"
    exit 1
fi 