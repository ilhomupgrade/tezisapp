#!/bin/bash

# Setup script for TEZIS-SUM bot
echo "🚀 Setting up TEZIS-SUM bot..."

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.11"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python 3.11+ required. Current version: $python_version"
    exit 1
fi

echo "✅ Python version OK: $python_version"

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📚 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Copy .env.example to .env if not exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env file and add your tokens!"
else
    echo "✅ .env file already exists"
fi

# Create data and logs directories
echo "📁 Creating directories..."
mkdir -p data logs

# Initialize database
echo "🗄️  Initializing database..."
alembic upgrade head

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your BOT_TOKEN and OPENAI_API_KEY"
echo "2. Run: source venv/bin/activate"
echo "3. Run: python run.py"
echo ""
echo "📖 Read README.md for more information"
