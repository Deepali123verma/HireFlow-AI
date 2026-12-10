# HireFlow AI

**An AI-Powered Recruitment Management Platform**

HireFlow AI is a full-stack recruitment management application that combines traditional recruitment workflows with AI-powered assistance. It helps manage jobs and candidates, process uploaded documents, and interact with recruitment data through a conversational AI assistant.

The application is designed to make recruitment workflows more efficient while maintaining transparency, secure access, and human control over AI-generated actions.

## Key Features

- **Job Management:** Create, view, update, and manage job listings.
- **Candidate Management:** Organize and manage candidate information throughout the recruitment process.
- **AI Assistant:** Interact with the recruitment system using natural language.
- **AI-Powered Data Access:** Retrieve relevant information from available recruitment data.
- **Document Processing:** Upload and process PDF, DOCX, and TXT documents.
- **Source References:** Provide context for AI-generated answers using relevant information sources.
- **Human-in-the-Loop Workflow:** Review and approve or reject AI-proposed actions before modifying recruitment records.
- **Authentication:** Secure user authentication using JWT.
- **Role-Based Access Control:** Manage permissions for Admin, Recruiter, and Hiring Manager roles.
- **API Documentation:** Explore and test backend APIs through Swagger UI.

## Technology Stack

| Layer               | Technologies              |
| ------------------- | ------------------------- |
| Frontend            | React, Vite, JavaScript   |
| Backend             | Python, FastAPI           |
| Database            | PostgreSQL                |
| ORM                 | SQLAlchemy                |
| Validation          | Pydantic                  |
| AI Integration      | Google Gemini             |
| Authentication      | JWT                       |
| Document Processing | PDF, DOCX, TXT processing |
| API Documentation   | Swagger UI, ReDoc         |
| Version Control     | Git, GitHub               |

## Project Architecture

The application follows a modular architecture with separate frontend and backend responsibilities.
```
hireflow-ai/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── security.py
│   │   │
│   │   ├── db/
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   │
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── .env.example
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── .env.example
│
├── DECISIONS.md
└── README.md
```

## Getting Started

Follow these instructions to run the application locally.

### Prerequisites

Make sure you have the following installed:

- Python 3.10 or later (as supported by the project dependencies)
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the Repository
```
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd hireflow-ai
```

### 2. Backend Setup

Navigate to the backend directory:
```
cd backend
```

Create and activate a virtual environment.



**Windows:**
```
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:
```
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file inside the backend directory using `.env.example` as a reference.



Configure the required values for:

- PostgreSQL database connection
- JWT authentication and security
- Google Gemini API credentials
- Other application-specific settings

Do not commit `.env` files, API keys, database passwords, or other sensitive credentials to GitHub.

### 4. Database Setup

1. Start your PostgreSQL server.
2. Create the application database.
3. Configure the database connection in the backend environment file.
4. Run the database initialization process supported by the project.

Ensure that the database connection is working before starting the backend.

### 5. Run the Backend

From the backend directory:
```
uvicorn app.main:app --reload
```

The backend will be available at:
```
http://127.0.0.1:8765
```

**API Documentation:**
```
http://127.0.0.1:8765/docs
```
```

### 6. Frontend Setup

Open a separate terminal and navigate to the frontend directory:
```
cd frontend
```

Install dependencies:
```
npm install
```

Create the frontend `.env` file using `.env.example` as a reference. Configure the backend API URL according to the frontend configuration.



Start the development server:
```
npm run dev
```

Open the local URL displayed by Vite in your terminal.

## Application Workflow

1. The user logs into the application.
2. Access is managed according to the assigned user role.
3. Jobs and candidate records can be managed through the recruitment dashboard.
4. Users can upload supported recruitment documents.
5. The AI assistant can answer questions using available recruitment data and document context.
6. Relevant sources help users understand where information comes from.
7. When the AI proposes a recruitment record modification, the user reviews the proposed action.
8. The modification proceeds only after explicit approval.

## Security Considerations

- JWT-based authentication for protected endpoints.
- Backend-side role and permission validation.
- Secure password handling.
- Environment-based configuration for sensitive credentials.
- Validation of incoming API data.
- Controlled handling of AI-proposed write operations.

## Technical Decisions

Important architectural and implementation decisions are documented separately in DECISIONS.md.

## Future Improvements

- Automated recruitment workflow enhancements.
- Advanced candidate filtering and matching.
- More detailed analytics and reporting.
- Improved document search and retrieval.
- Production monitoring and performance optimization.

## Author

**Deepali Verma**



GitHub: [Deepali123verma](https://github.com/Deepali123verma)

-
