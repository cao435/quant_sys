# Quant Research Assistant - arXiv Portfolio Management Papers Agent

A sophisticated AI-powered research assistant that automatically collects, processes, and analyzes portfolio management papers from arXiv, providing intelligent Q&A capabilities through a modern web interface.

## 🚀 Features

- **Automated Paper Collection**: Daily downloads of latest portfolio management papers from arXiv
- **Intelligent PDF Processing**: Advanced text extraction and cleaning pipeline
- **Smart Chunking & Embedding**: Optimized document segmentation with Silicon Flow embeddings
- **Vector Search**: High-performance retrieval using ChromaDB
- **AI-Powered Chat**: Interactive Q&A using Silicon Flow's OpenAI-compatible API
- **Evaluation Framework**: RAGAs-based quality assessment for responses
- **Modern UI**: React-based frontend with real-time updates
- **RESTful API**: FastAPI backend with comprehensive endpoints

## 🏗️ System Architecture

```mermaid
graph TB
    subgraph "Data Sources"
        A[arXiv API]
        B[PDF Files]
    end
    
    subgraph "Backend Services"
        C[FastAPI Server]
        D[Paper Crawler]
        E[PDF Processor]
        F[Text Chunker]
        G[Embedding Service]
        H[Vector Database]
        I[Chat Service]
        J[Evaluation Service]
    end
    
    subgraph "Storage"
        K[ChromaDB]
        L[File System]
        M[SQLite/PostgreSQL]
    end
    
    subgraph "Frontend"
        N[React App]
        O[React Query]
    end
    
    subgraph "External APIs"
        P[Silicon Flow API]
    end
    
    A --> D
    D --> B
    B --> E
    E --> F
    F --> G
    G --> H
    H --> K
    C --> I
    I --> P
    I --> K
    J --> P
    N --> O
    O --> C
    C --> M
    E --> L
```

## 📁 Project Structure

```
quant_sys/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── endpoints/
│   │   │   │   ├── papers.py
│   │   │   │   ├── chat.py
│   │   │   │   └── evaluation.py
│   │   │   └── deps.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   └── database.py
│   │   ├── services/
│   │   │   ├── arxiv_crawler.py
│   │   │   ├── pdf_processor.py
│   │   │   ├── text_chunker.py
│   │   │   ├── embedding_service.py
│   │   │   ├── vector_store.py
│   │   │   ├── chat_service.py
│   │   │   └── evaluation_service.py
│   │   ├── models/
│   │   │   ├── paper.py
│   │   │   ├── chat.py
│   │   │   └── evaluation.py
│   │   ├── utils/
│   │   │   ├── text_processing.py
│   │   │   └── file_utils.py
│   │   └── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Chat/
│   │   │   ├── PaperList/
│   │   │   ├── Evaluation/
│   │   │   └── Layout/
│   │   ├── hooks/
│   │   │   ├── useQueries/
│   │   │   │   ├── usePapers.js
│   │   │   │   ├── useChat.js
│   │   │   │   └── useEvaluation.js
│   │   │   └── useMutations/
│   │   │       ├── useUploadPaper.js
│   │   │       └── useSendMessage.js
│   │   ├── pages/
│   │   │   ├── Dashboard.js
│   │   │   ├── Chat.js
│   │   │   └── Evaluation.js
│   │   ├── utils/
│   │   │   ├── api.js
│   │   │   └── constants.js
│   │   ├── App.js
│   │   └── index.js
│   ├── package.json
│   ├── Dockerfile
│   └── .env.example
├── data/
│   ├── papers/
│   ├── embeddings/
│   └── processed/
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 🛠️ Tech Stack

### Backend
- **FastAPI**: High-performance Python web framework
- **LangChain**: Framework for building LLM applications
- **ChromaDB**: Vector database for similarity search
- **Silicon Flow API**: OpenAI-compatible embeddings and chat models
- **RAGAs**: Evaluation framework for RAG applications
- **SQLAlchemy**: Database ORM
- **Celery**: Asynchronous task queue
- **Redis**: Cache and message broker

### Frontend
- **React**: Modern JavaScript library for building user interfaces
- **React Query**: Data fetching and state management
- **TypeScript**: Type-safe JavaScript
- **Tailwind CSS**: Utility-first CSS framework
- **Axios**: HTTP client for API requests

### Data Processing
- **PyMuPDF**: PDF text extraction
- **spaCy**: Natural language processing
- **scikit-learn**: Text processing utilities
- **Sentence Transformers**: Text embedding models

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 16+
- Docker (optional)
- Redis (for task queue)

### 1. Environment Setup

```bash
# Clone the repository
git clone <repository-url>
cd quant_sys

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Frontend setup
cd ../frontend
npm install
```

### 2. Configuration

Create environment files:

**Backend (`backend/.env`)**:
```env
# Silicon Flow API
SILICON_FLOW_API_KEY=your_silicon_flow_api_key
SILICON_FLOW_BASE_URL=https://api.siliconflow.cn/v1

# Database
DATABASE_URL=sqlite:///./quant_sys.db

# Vector Database
CHROMA_PERSIST_DIRECTORY=./data/chroma

# Redis
REDIS_URL=redis://localhost:6379

# Application
SECRET_KEY=your-secret-key
DEBUG=True
CORS_ORIGINS=["http://localhost:3000"]
```

**Frontend (`frontend/.env`)**:
```env
REACT_APP_API_BASE_URL=http://localhost:8000
REACT_APP_WS_URL=ws://localhost:8000/ws
```

### 3. Database Setup

```bash
cd backend
python -m app.core.database init
```

### 4. Start Services

**Development Mode:**
```bash
# Start Redis (required for background tasks)
redis-server

# Start backend
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start Celery worker (in another terminal)
cd backend
celery -A app.core.celery worker --loglevel=info

# Start frontend (in another terminal)
cd frontend
npm start
```

**Production Mode (Docker):**
```bash
docker-compose up -d
```

## 📊 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

- `GET /api/v1/papers/` - List all papers
- `POST /api/v1/papers/sync` - Trigger manual sync from arXiv
- `POST /api/v1/chat/` - Send chat message
- `GET /api/v1/chat/history` - Get chat history
- `POST /api/v1/evaluation/evaluate` - Evaluate RAG response
- `GET /api/v1/evaluation/metrics` - Get evaluation metrics

## 🔄 Data Pipeline

### 1. Paper Collection
- **Automated**: Scheduled daily at 00:00 UTC
- **Manual**: Via API endpoint or admin interface
- **Source**: arXiv Portfolio Management (q-fin.PM) category

### 2. PDF Processing
- Download PDF files from arXiv
- Extract text using PyMuPDF
- Clean and normalize text
- Extract metadata (title, authors, abstract, etc.)

### 3. Text Chunking
- Semantic chunking using spaCy
- Overlap strategy for context preservation
- Configurable chunk size (default: 1000 tokens)

### 4. Embedding Generation
- Silicon Flow embedding models
- Batch processing for efficiency
- Store embeddings in ChromaDB

### 5. Vector Storage
- ChromaDB with persistence
- Metadata filtering capabilities
- Similarity search optimization

## 🧠 AI Models

### Embedding Model
- **Provider**: Silicon Flow
- **Model**: text-embedding-ada-002 compatible
- **Dimension**: 1536
- **Use Case**: Document and query embeddings

### Chat Model
- **Provider**: Silicon Flow
- **Model**: GPT-3.5-turbo compatible
- **Use Case**: Question answering and chat

## 📈 Evaluation Framework

### RAGAs Metrics
- **Context Precision**: Relevance of retrieved context
- **Context Recall**: Coverage of relevant information
- **Faithfulness**: Factual accuracy of responses
- **Answer Relevancy**: Relevance to user question

### Custom Metrics
- **Response Time**: Query processing speed
- **User Satisfaction**: Explicit user feedback
- **Citation Accuracy**: Correct paper references

## 🔧 Configuration

### Model Configuration
```python
# config.py
EMBEDDING_MODEL = "text-embedding-ada-002"
CHAT_MODEL = "gpt-3.5-turbo"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
TOP_K_RETRIEVAL = 5
```

### Crawling Configuration
```python
# arxiv_crawler.py
ARXIV_CATEGORIES = ["q-fin.PM", "q-fin.GN"]
MAX_PAPERS_PER_DAY = 100
CRAWL_SCHEDULE = "0 0 * * *"  # Daily at midnight
```

## 🚀 Deployment

### Docker Deployment
```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Scale services
docker-compose up -d --scale backend=3
```

### Production Considerations
- Use PostgreSQL instead of SQLite
- Set up proper Redis cluster
- Configure reverse proxy (Nginx)
- Enable SSL/TLS
- Set up monitoring and logging
- Configure backup strategies

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/ -v

# Frontend tests
cd frontend
npm test

# Integration tests
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

## 📝 Development Guidelines

### Code Style
- Python: Follow PEP 8, use Black formatter
- JavaScript: Use ESLint and Prettier
- Type hints required for Python functions
- TypeScript preferred for React components

### Git Workflow
1. Create feature branch from `main`
2. Make changes with descriptive commits
3. Add tests for new features
4. Submit pull request with description
5. Code review and merge

## 📚 Related Resources

- [arXiv API Documentation](https://arxiv.org/help/api)
- [LangChain Documentation](https://python.langchain.com/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [RAGAs Documentation](https://docs.ragas.io/)
- [Silicon Flow API](https://docs.siliconflow.cn/)

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- arXiv for providing open access to research papers
- The LangChain community for excellent documentation
- ChromaDB team for the vector database solution
- Silicon Flow for providing AI model APIs
- RAGAs team for the evaluation framework

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **Email**: support@yourproject.com

---

**Happy Research! 🚀📊🤖**
