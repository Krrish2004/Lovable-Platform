# Lovable Simple - AI Website Generator

A simplified clone of Lovable.dev that generates complete websites from natural language using **Ollama + DeepSeek**. No authentication, no complex features - just pure AI-powered website generation with live preview.

## 🎯 What This Does

Type "hello" → Get a complete website with HTML, CSS, and JS → Edit and preview in real-time → Download your files.

## 🚀 Quick Start

### Option 1: Docker (Recommended)
```bash
# 1. Start all services
docker-compose up -d

# 2. Pull the AI model (wait for services to start first)
docker exec -it lovable-simple-ollama-1 ollama pull deepseek-coder

# 3. Open your browser
open http://localhost:3000
```

### Option 2: Manual Setup
```bash
# Backend
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver &

# Frontend  
cd frontend
npm install
npm run dev &

# Ollama (install from https://ollama.com)
ollama serve &
ollama pull deepseek-coder
```

## ✨ Features

- ✅ **Natural Language to Website**: Type any description, get a complete website
- ✅ **Live Code Preview**: See your website render in real-time
- ✅ **Monaco Code Editor**: Professional code editing experience
- ✅ **File Tree Navigation**: Organize and switch between generated files
- ✅ **Local AI**: No API keys needed, runs offline with Ollama
- ✅ **Zero Setup**: Docker Compose handles everything
- ✅ **Export & Download**: Copy or save your generated files

## 🎨 Example Prompts

- `"hello"` - Simple hello world page
- `"Create a landing page for a coffee shop"` - Business landing page
- `"Make a portfolio website for a developer"` - Personal portfolio
- `"Build a blog homepage with recent posts"` - Blog interface
- `"Design a restaurant menu page"` - Interactive menu

## 🏗️ Architecture

```
Frontend (React + Monaco Editor) 
    ↓ REST API
Django Backend
    ↓ HTTP API  
Ollama + DeepSeek LLM
    ↓ File Storage
SQLite Database
```

## 🎯 Perfect For

- **Learning AI Development**: Understand how AI website generation works
- **Rapid Prototyping**: Quickly generate website mockups and prototypes
- **Educational Projects**: Teach AI/web development concepts
- **Experimentation**: Test different AI models and prompts
- **Local Development**: No cloud dependencies or API costs

## 🚀 Next Steps

1. **Try different prompts** to see what the AI can generate
2. **Modify the system prompt** to change AI behavior
3. **Add new file types** (e.g., JSON, XML, Markdown)
4. **Experiment with different AI models** available in Ollama
5. **Extend the UI** with additional features you need

---

**Start generating websites with AI in under 5 minutes!** 🎉