# AI Notes – ClaimDesk

## 1. Project Overview
ClaimDesk is a FastAPI-based employee expense claim management application.

It supports:
- Employee claim creation and editing.
- Receipt uploads and duplicate receipt detection.
- Manager and Finance approval workflows.
- JWT-based authentication and role-based authorization.
- Notifications and Server-Sent Events (SSE).

## 2. AI Assistance
ChatGPT was used as a learning and development assistant during implementation.

AI assistance included:
- Explaining FastAPI concepts and project architecture.
- Understanding Pydantic validation and API schemas.
- Learning JWT authentication and password hashing.
- Debugging API and pytest errors.
- Understanding Dockerfiles and Docker Compose.
- Reviewing implementation steps and explaining technical decisions.

All generated suggestions were reviewed and tested during development.

## 3. Important Technical Decisions
- Used FastAPI to develop REST API endpoints.
- Used Pydantic for request validation and response schemas.
- Used JWT for authentication.
- Used role-based access control for Employee, Manager, and Finance roles.
- Used receipt hashing to identify duplicate uploads.
- Used Server-Sent Events for notification streaming.
- Used pytest and HTTPX for API testing.
- Used Docker and Docker Compose to containerize and run the API.

## 4. Testing
The application test suite was executed using:

`uv run pytest`

Latest reported result: **19 tests passed**.

## 5. Docker
- Created a Dockerfile to build the ClaimDesk API image.
- Created a `.dockerignore` file.
- Created `docker-compose.yml` to run the API service.
- Verified the application using `/`, `/health`, and `/docs`.

## 6. Current Limitations
- Application data is currently stored in in-memory dictionaries.
- Data is not persistent after the application restarts.
- Database integration has not yet been implemented.
