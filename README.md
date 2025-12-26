# PolyVibe - AI Code Assistant

<p align="center">
  <img src="images/main.png" alt="PolyVibe Main Interface" width="800"/>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License"></a>
  <a href="https://github.com/yourusername/polyvibe"><img src="https://img.shields.io/badge/GitHub-Repository-blue" alt="GitHub"></a>
  <a href="#"><img src="https://img.shields.io/badge/version-1.0.0-green" alt="Version"></a>
</p>

PolyVibe is a powerful, open-source AI code assistant with multi-provider LLM support, built with Vue 3 + Vite frontend and FastAPI backend. While many agent-based CLI tools exist, PolyVibe is constructed with **token efficiency** in mind designed for developers who already know their codebase and need to modify specific files, refactor code, or implement targeted changes without wasteful context overhead. It offers a modern, intuitive interface for developers to interact with AI models, manage codebases, and streamline development workflows.

**Development Note**: This entire tool including its architecture, design, and even this README was generated using vibecoding (AI-assisted development), primarily with DeepSeek and Gemini 2.5 models. There are many opportunities for improvement, especially in terminal usage and more powerful context suggestions contributions welcome!

## 📋 Table of Contents
- [✨ Features](#-features)
- [🖼️ Screenshots](#️-screenshots)
- [🚀 Getting Started](#-getting-started)
- [⚙️ Configuration](#️-configuration)
- [📖 Usage Guide](#-usage-guide)
- [🔧 Advanced Features](#-advanced-features)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)
- [🙏 Acknowledgments](#-acknowledgments)

## ✨ Features

### 🤖 **Multi‑Provider LLM Support**
- **Google Gemini** – Advanced reasoning and code generation
- **DeepSeek** – High‑performance coding models
- **Alibaba Qwen** – Long‑context models (up to 1M tokens)
- **Zhipu GLM** – Chinese‑optimized models with large context windows
- **Customizable settings** per provider (temperature, top‑p, max tokens, etc.)

### 🗂️ **Codebase Management**
- **File Explorer** – Browse, open, and edit files directly in the interface
- **Project‑aware sessions** – Keep context per project or directory
- **Ignore patterns** – Exclude files/folders from indexing (`.gitignore`‑style)
- **Real‑time file viewing** – Syntax‑highlighted code preview

### 💬 **Intelligent Chat Interface**
- **Collapsible message threads** – Expand/collapse individual responses
- **Code block actions** – Apply code changes directly to files, branch conversations
- **Font‑size controls** – Adjust readability on the fly
- **Chat summarization** – Condense long conversations into concise summaries
- **Prompt refinement** – Enhance vague prompts with AI‑suggested context
- **Token‑efficient workflows** – Designed for targeted file modifications without unnecessary context overhead

### 🔍 **Context Enhancement**
- **Embedding‑based search** – Semantic search across your codebase
- **Automatic context suggestions** – AI recommends relevant files for your query
- **Manual context refinement** – Add/remove files from the conversation context
- **Session‑based memory** – Maintain context across multiple interactions

### ⚙️ **Developer Tools**
- **Integrated terminal** – Run commands without leaving the app
- **Git integration** – View diffs, commit, branch, and push from the UI
- **Codebase indexing** – Create embeddings with ChromaDB for semantic search and context suggestions
- **Session management** – Save, load, and organize your chat sessions
- **Preset manager** – Define and manage reusable prompt templates for common tasks (code review, refactoring, documentation, testing, etc.)

### 🎨 **Modern UI/UX**
- **Resizable panels** – Adjust file explorer, chat, and terminal sizes
- **Dark/light theme** – Built‑in theme switching (planned)
- **Responsive design** – Works on desktop and tablet screens
- **Keyboard shortcuts** – Speed up common actions

## 🖼️ Screenshots

| Main Interface | Chat with Code Actions                                                         | Terminal Interface |
|----------------|--------------------------------------------------------------------------------|----------------------------|
| <img src="images/main.png" alt="Main Interface" width="250"/> | <img src="images/chat_summary.png" alt="Chat with Code Actions" width="250"/>  | <img src="images/terminal.png" alt="Terminal Interface" width="250"/> |
| *File explorer, chat history, and input area* | *Summarize chat history using AI and define granularity level* | *Integrated terminal interface* |

| Context Suggestions | Prompt Refinement | Context Selection |
|---------------------|-------------------|-------------------|
| <img src="images/context_suggest.png" alt="Context Suggestions" width="250"/> | <img src="images/refine_prompt.png" alt="Prompt Refinement" width="250"/> | <img src="images/refine_prompt_context.png" alt="Context Selection" width="250"/> |
| *Use project indexing and apply suggestions based on the user prompt* | *Reformulate prompt using LLM model with different granularity* | *Select what context file you want to send along with your prompt* |

## 🚀 Getting Started

### Prerequisites
- **Python 3.8+** (backend)
- **Node.js 18+** (frontend)
- **Git** (optional, for git integration)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/polyvibe.git  # Replace 'yourusername' with your GitHub username
   cd polyvibe
   ```

2. **Set up the backend**
   ```bash
   cd backend
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   
   pip install -r requirements.txt
   ```

3. **Set up the frontend**
   ```bash
   cd ../frontend
   npm install
   ```

4. **Configure API keys**
   API keys are configured **via the UI only** for security and convenience:
   - Start the application (see "Running the Application" below)
   - Click the **Settings** icon (gear) in the top-right
   - Navigate to **API Keys** section
   - Enter your keys for Gemini, DeepSeek, Qwen, and/or GLM
   - Keys are stored locally in the `.polyvibe` directory within your user's home folder (e.g., `C:\Users\YourName\.polyvibe` or `~/.polyvibe`), NOT in the project directory.

   > **Note**: The `.env.example` file is provided as a reference for possible future configuration options. Currently, PolyVibe does not use environment variables—all configuration is done through the UI.
   > **Security Tip**: The browser caches these settings in Local Storage to persist your session. If you are using a shared computer, use **Incognito/Private Mode** to ensure keys are removed from the browser when you close the window.

### Running the Application

1. **Start the backend** (FastAPI server from `backend` directory)
   ```bash
   uvicorn main:app --reload --port 8001
   ```
   The FastAPI backend will run on `http://127.0.0.1:8001` with hot reload enabled

2. **Start the frontend** (from `frontend` directory)
   ```bash
   npm run dev
   ```
   The frontend will run on `http://localhost:5173`

3. **Open your browser** and navigate to `http://localhost:5173`

## ⚙️ Configuration

### LLM Provider Settings
Each provider can be configured individually through the UI:
- **Temperature** – Controls randomness (0 = deterministic, 2 = creative)
- **Top‑P** – Nucleus sampling for focused generation
- **Max tokens** – Limit response length
- **Stop sequences** – Custom stop tokens for code blocks
- **Frequency/presence penalty** – Reduce repetition

### Project Settings
- **Root directory** – Set the base path for file operations
- **Ignore patterns** – Glob patterns to exclude files from indexing
- **Session auto‑save** – Automatically save session state

### Embedding & Search
- **ChromaDB integration** – Local vector store for code embeddings
- **Sentence‑transformers** – Pre‑trained models for semantic search
- **Indexing strategies** – Whole‑file or chunk‑based indexing

### Project Indexing with ChromaDB
PolyVibe uses a sophisticated indexing system powered by **ChromaDB** (a local vector database) and **sentence‑transformers** to enable semantic search across your codebase.

#### How It Works
1. **File Scanning** – When you start a session, PolyVibe scans your project directory for source code files (`.py`, `.js`, `.vue`, `.ts`, `.md`, etc.)
2. **Intelligent Chunking** – Files are split into context‑rich chunks with:
   - **Context headers** – Each chunk includes file path and keyword context
   - **Overlap strategy** – Configurable chunk overlap (default: 50 tokens) maintains continuity
   - **AST‑based parsing** – For supported languages, uses tree‑sitter for semantic chunking
3. **Embedding Generation** – Chunks are converted to vector embeddings using pre‑trained models (`all‑MiniLM‑L6‑v2`, `multi‑qa‑MiniLM‑L6‑cos‑v1`, `all‑mpnet‑base‑v2`)
4. **Vector Storage** – Embeddings are stored in ChromaDB with metadata (file path, chunk number, file type, session ID)
5. **Incremental Updates** – The system detects file changes and performs smart incremental re‑indexing

#### Semantic Search Algorithm
When you type a query, PolyVibe uses a **tiered ranking system**:

1. **Keyword‑aware scoring** – Matches query keywords against filenames (highest priority)
2. **Semantic similarity** – Compares query embedding against chunk embeddings
3. **Context‑aware boosting** – Boosts scores for files matching key context terms (`git`, `route`, `service`, `component`, etc.)
4. **Aggregate ranking** – Combines multiple chunk scores per file for final ranking

#### Configuration Options
- **Model selection** – Choose from multiple sentence‑transformer models
- **Chunk size** – Adjust token window (default: 512)
- **Ignore patterns** – Exclude files/folders using glob patterns
- **File type filters** – Limit search to specific file extensions

This system enables **"Use project indexing and apply suggestions based on the user prompt"** (as shown in the `context_suggest.png` screenshot) by finding semantically relevant code files for any development task.

## 📖 Usage Guide

### Starting a New Session
1. Click **"New Session"** in the session manager
2. Choose a project root directory
3. Select an LLM provider and adjust settings if needed
4. Begin chatting – the AI will use your codebase as context

### Working with Files
- **Open files** – Click any file in the explorer to view its content
- **Apply code changes** – Click the "Apply to file" button in a code block
- **Branch conversations** – Create alternative solution paths from any message

### Using the Terminal
- Switch to **Terminal Mode** via the header button
- Run shell commands directly in the integrated xterm.js terminal
- Output is captured and can be copied or shared

### Managing Context
- **Automatic suggestions** – The AI will recommend relevant files as you chat
- **Manual refinement** – Use the "Refine Context" modal to add/remove files
- **Embedding search** – Search your codebase semantically for similar code

### Using Preset Templates
PolyVibe includes a powerful preset system to streamline common development tasks:

**Built‑in Presets:**
- **Initial Project Analysis** – Get a quick overview of your codebase structure
- **Provide Full Code** – Request complete file contents without placeholders
- **Code Reviewer** – Professional code review with bug detection and suggestions
- **Refactor Pro** – Code refactoring for readability and performance
- **Doc Writer** – Generate comprehensive documentation in Markdown
- **Test Case** – Create comprehensive unit test suites
- **Explain This Code** – Detailed line‑by‑line explanations
- **Format Code** – Standard code formatting without logic changes

**Using Presets:**
1. Open the **Preset Manager** in the right panel
2. **Toggle presets** on/off for your current session
3. **Mark favorites** for quick access in the prompt input bar
4. **Create custom presets** for your specific workflows
5. Presets can be positioned **before** or **after** your main prompt

**Favorite Presets** appear as quick‑toggle buttons above the prompt input for instant access.

## 🔧 Advanced Features

### Ensemble Mode
Combine multiple LLM providers for:
- **Voting** – Aggregate responses from different models
- **Fallback** – Automatically switch providers if one fails
- **Specialization** – Route specific task types to optimal providers

### Token Analytics
- Track token usage per provider
- Estimate costs for commercial APIs
- Set budgets and usage limits

### Custom Tools & Plugins
Extend PolyVibe with:
- **Custom providers** – Implement support for additional LLM APIs
- **File processors** – Add support for new file types
- **UI components** – Create custom panels or modal dialogs

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

1. **Fork the repository**
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit your changes** (`git commit -m 'Add amazing feature'`)
4. **Push to the branch** (`git push origin feature/amazing-feature`)
5. **Open a Pull Request**

### Development Guidelines
- Follow existing code style (Vue 3 `<script setup>`, FastAPI patterns)
- Write tests for new features
- Update documentation accordingly

## 📄 License

This project is licensed under the **MIT License** – see the [LICENSE](LICENSE) file for details.

You are free to:
- Use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies
- Use the software for commercial purposes
- Use the software privately

The only requirement is to include the original copyright notice and license text.

## 🙏 Acknowledgments

- **Vue.js** – Progressive JavaScript framework
- **FastAPI** – Modern Python web framework
- **ChromaDB** – Vector database for embeddings
- **Monaco Editor** – Code editor that powers VS Code
- **xterm.js** – Terminal front‑end component
- **All LLM providers** – Google, DeepSeek, Alibaba, Zhipu AI

---

<p align="center">
  Made with ❤️ by the PolyVibe Contributors
</p>
