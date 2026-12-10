# Technical Decisions – HireFlow AI

## 1. Architecture & Technology Selection

I chose a modular full-stack architecture to keep the application maintainable and separate frontend responsibilities from backend business logic.

- **Frontend – React + Vite:** Selected for its component-based structure, reusable UI elements, and fast development workflow.
- **Backend – Python + FastAPI:** Chosen for its clean API architecture, request validation through Pydantic, asynchronous capabilities, and automatic API documentation.
- **Database – PostgreSQL:** Used for reliable relational storage of recruitment data, including users, jobs, and candidates.
- **ORM – SQLAlchemy:** Selected to manage database interactions through Python models and structured queries.

## 2. AI Integration Strategy

Google Gemini is integrated through the backend to power the AI assistant.

I kept AI-related operations on the server side to protect API credentials and maintain control over interactions with application data.

The assistant is intended to provide context-aware responses using available recruitment information and uploaded documents rather than relying exclusively on generic AI responses.

## 3. Data Access & Security

Security is treated as a backend responsibility.

- JWT-based authentication is used to authenticate users.
- Role-Based Access Control (RBAC) separates permissions for Admin, Recruiter, and Hiring Manager roles.
- Passwords are handled using secure hashing.
- API access and sensitive operations are protected through backend authorization checks.
- Environment variables are used for configuration and sensitive credentials.

## 4. Document Processing

The application supports PDF, DOCX, and TXT document formats.

Document processing is handled by the backend, keeping file handling and content extraction separate from frontend responsibilities. This also provides a foundation for using uploaded document content as context for AI-assisted queries.

## 5. Human-in-the-Loop Approval

A key design decision was to prevent AI-generated suggestions from directly modifying recruitment records.

AI-proposed actions follow an approval-based workflow: users can review a proposed change and explicitly approve or reject it before the corresponding write operation is performed.

This approach prioritizes user control, accountability, and safer AI-assisted automation.

## 6. Maintainability & Development Approach

The backend is organized into separate modules for routes, models, schemas, database configuration, and services.

This separation keeps responsibilities clear, makes individual components easier to test, and supports future enhancements without requiring major architectural changes.

**Overall Decision:** The focus was to build a practical recruitment application that combines structured data management with AI assistance while keeping security, transparency, and human control central to the design.