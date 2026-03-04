#!/bin/bash
# Installation script for Docker Prune Scheduler

echo "🐳 Installing Docker Prune Scheduler..."

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is required but not installed."
    exit 1
fi

# Install dependencies
echo "📦 Installing Python dependencies..."
pip3 install --user docker python-crontab

# Make script executable
chmod +x docker_prune_scheduler.py

# Create symlink
mkdir -p ~/.local/bin
ln -sf "$(pwd)/docker_prune_scheduler.py" ~/.local/bin/docker-prune

# Add to PATH if needed
if [[ ! ":$PATH:" == *":$HOME/.local/bin:"* ]]; then
    echo ""
    echo "⚠️  Add ~/.local/bin to your PATH:"
    echo "   export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo ""
    echo "   Add this to your ~/.bashrc or ~/.zshrc"
fi

echo "✅ Installation complete!"
echo ""
echo "Try it out:"
echo "  docker-prune run --dry-run"
echo "  docker-prune status"
