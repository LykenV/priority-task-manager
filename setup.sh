#!/bin/bash
# Setup and Build Script for Priority Task Manager

echo "==================================="
echo "Priority Task Manager - Setup"
echo "==================================="
echo ""

# Check if we're in the right directory
if [ ! -f "package.json" ]; then
    echo "❌ Error: package.json not found. Please run this from the project directory."
    exit 1
fi

echo "📦 Installing dependencies..."
npm install

if [ $? -ne 0 ]; then
    echo "❌ npm install failed!"
    exit 1
fi

echo ""
echo "✅ Dependencies installed!"
echo ""
echo "What would you like to do?"
echo ""
echo "1. Run in development mode (npm start)"
echo "2. Build Linux AppImage (npm run build)"
echo "3. Build AppImage + .deb (npm run build-all)"
echo "4. Initialize Git repository and push to GitHub"
echo "5. Exit"
echo ""
read -p "Enter your choice (1-5): " choice

case $choice in
    1)
        echo ""
        echo "🚀 Starting in development mode..."
        npm start
        ;;
    2)
        echo ""
        echo "🔨 Building AppImage..."
        npm run build
        echo ""
        if [ -f "dist/Priority-Task-Manager-1.0.0.AppImage" ]; then
            echo "✅ Build complete!"
            echo "📁 AppImage location: dist/Priority-Task-Manager-1.0.0.AppImage"
            echo ""
            echo "To run it:"
            echo "  chmod +x dist/Priority-Task-Manager-*.AppImage"
            echo "  ./dist/Priority-Task-Manager-*.AppImage"
        fi
        ;;
    3)
        echo ""
        echo "🔨 Building AppImage and .deb..."
        npm run build-all
        echo ""
        if [ -f "dist/Priority-Task-Manager-1.0.0.AppImage" ]; then
            echo "✅ Build complete!"
            echo "📁 Files created:"
            ls -lh dist/
        fi
        ;;
    4)
        echo ""
        echo "🔧 Git Setup"
        echo ""
        
        # Check if git is initialized
        if [ ! -d ".git" ]; then
            echo "Initializing Git repository..."
            git init
            git add .
            git commit -m "Initial commit: Priority Task Manager v1.0.0"
            echo ""
            echo "✅ Git repository initialized and files committed!"
            echo ""
        else
            echo "ℹ️  Git repository already exists."
            echo ""
        fi
        
        read -p "Enter your GitHub repository URL (e.g., https://github.com/username/priority-task-manager.git): " repo_url
        
        if [ -z "$repo_url" ]; then
            echo "❌ No repository URL provided. Skipping push."
        else
            echo ""
            echo "🔗 Adding remote..."
            git remote remove origin 2>/dev/null
            git remote add origin "$repo_url"
            
            echo "📤 Pushing to GitHub..."
            git branch -M main
            git push -u origin main
            
            if [ $? -eq 0 ]; then
                echo ""
                echo "✅ Successfully pushed to GitHub!"
                echo "🌐 Your repository: $repo_url"
            else
                echo ""
                echo "❌ Push failed. Make sure:"
                echo "  1. The repository exists on GitHub"
                echo "  2. You have the correct permissions"
                echo "  3. You're authenticated (SSH key or token)"
            fi
        fi
        ;;
    5)
        echo "👋 Goodbye!"
        exit 0
        ;;
    *)
        echo "❌ Invalid choice!"
        exit 1
        ;;
esac

echo ""
echo "==================================="
echo "Done!"
echo "==================================="