<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/images/banner-dark.webp">
  <img alt="Lovable Simple: Describe a website in one line and a local model writes it." src=".github/images/banner-light.webp" width="100%">
</picture>

# Lovable Simple - AI Website Generator

A simplified clone of Lovable.dev that generates complete websites from natural language using **Ollama + DeepSeek**. No authentication, no complex features - just pure AI-powered website generation with live preview.

## 🎯 What This Does

Type "hello" → Get a complete website with HTML, CSS, and JS → Edit and preview in real-time → Download your files.

## 🚀 Quick Start

### Option 1: Docker (Recommended)
```bash
# 1. Clone and start all services
git clone https://github.com/Krrish2004/Lovable-Platform.git
cd Lovable-Platform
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

### Key Components:
- **Frontend**: React workspace with prompt input, code editor, and live preview
- **Backend**: Django API for AI generation and file management
- **AI Engine**: Ollama running DeepSeek model locally
- **Storage**: Simple SQLite for project tracking

## 📁 Project Structure

```
lovable-simple/
├── backend/                    # Django API
│   ├── apps/ai_generator/     # AI generation service
│   ├── apps/file_manager/     # File operations
│   └── config/                # Django settings
├── frontend/                   # React workspace
│   ├── src/components/        # UI components
│   │   ├── Workspace.tsx      # Main workspace
│   │   ├── CodeEditor.tsx     # Monaco editor
│   │   ├── PreviewPane.tsx    # Live preview
│   │   └── ...
│   └── ...
├── docker-compose.yml          # Development setup
└── README.md
```

## 🔧 Development

### Adding New Features
1. **AI Prompts**: Modify `backend/apps/ai_generator/services.py`
2. **UI Components**: Add to `frontend/src/components/`
3. **API Endpoints**: Extend `backend/apps/ai_generator/views.py`

### Customizing AI Behavior
Edit the system prompt in `OllamaService._build_system_prompt()` to change how the AI generates websites.

### Using Different Models
Change `OLLAMA_MODEL` in docker-compose.yml:
- `deepseek-coder` - Best for code generation
- `deepseek-chat` - Better for conversational responses
- `codellama` - Alternative code model

## 🐛 Troubleshooting

### Ollama Issues
```bash
# Check if Ollama is running
docker logs lovable-simple-ollama-1

# Restart Ollama service
docker-compose restart ollama

# Pull model manually
docker exec -it lovable-simple-ollama-1 ollama pull deepseek-coder
```

### Backend Issues
```bash
# Check Django logs
docker logs lovable-simple-backend-1

# Reset database
docker exec -it lovable-simple-backend-1 python manage.py migrate
```

### Frontend Issues
```bash
# Restart frontend
docker-compose restart frontend

# Check Node logs
docker logs lovable-simple-frontend-1
```

## 📊 What's Different from Full Lovable.dev

### ✅ What We Kept
- Natural language to website generation
- Live code preview and editing
- File management and organization
- Professional workspace UI

### ❌ What We Removed
- User authentication and accounts
- Real-time collaboration features
- GitHub integration and version control
- Deployment and hosting features
- Payment and subscription system
- Complex security and permissions
- Team management features
- Enterprise integrations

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

## 📝 License

MIT License - Feel free to use and modify for your projects!

---

**Start generating websites with AI in under 5 minutes!** 🎉 