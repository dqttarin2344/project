#!/usr/bin/env bash
set -euo pipefail

# Install Ollama if not present
if ! command -v ollama >/dev/null 2>&1; then
  echo "Installing Ollama..."
  curl -fsSL https://ollama.com/install.sh | sh
else
  echo "Ollama already installed: $(ollama --version)"
fi

# Pull required models
echo "Pulling mistral:7b (default agents)..."
ollama pull mistral:7b

echo "Pulling qwen2.5:14b (synthesizer)..."
ollama pull qwen2.5:14b

echo ""
echo "Installed models:"
ollama list
