# Copilot Instructions for ChatTCU-Gabi

## Project Overview
- **ChatTCU-Gabi** is a modular Python backend, organized by domain-driven folders under `src/`.
- Key domains: controllers (API logic), core (business logic), service (application services), infrastructure (external integrations), and util (shared helpers).
- The project is designed for extensibility and clear separation of concerns.
- Uses LLM-related libraries (`langchain`, `openai`, `tiktoken`). If handling large context windows or prompt management, prefer using context7 or similar context-aware patterns for chunking, summarization, or token counting.

## Architecture & Patterns
- **Controllers** (`src/controller/`): Handle API endpoints and orchestrate requests. Example: `process_audio_controller.py` for audio processing routes.
- **Core** (`src/core/`): Contains business logic, e.g., `audio_handler.py`, `transcribe_handler.py`.
- **Service** (`src/service/`): Application-level services, e.g., `gabi_service.py` for main orchestration.
- **Infrastructure** (`src/infrastructure/`): Integrations with Azure Blob, Cosmos DB, security, and routing.
- **Domain** (`src/domain/`): Schemas and enums for data validation and status tracking.
- **Decorator** (`src/decorator/`): Cross-cutting concerns like tracing and timing.
- **Util** (`src/util/`): Utility functions and helpers.

## Developer Workflows
- **Build & Run**: Use `run.sh` for starting the application. Docker and Kubernetes manifests are provided for containerized/cloud deployments.
- **Testing**: Tests are in `src/tests/`. Use `pytest` with `pytest.ini` and `requirements_test.txt` for test dependencies.
- **Configuration**: Environment and logging configs are in `src/conf/` and `src/infrastructure/env.py`.
- **CI/CD**: Managed via `Jenkinsfile` and `Makefile` for automation. SonarQube integration via `sonar-project.properties`.

## Conventions & Practices
- **Imports**: Use absolute imports rooted at `src/`.
- **Error Handling**: Centralized in `src/exceptions/`.
- **Environment Variables**: Managed in `src/conf/env.py` and `src/infrastructure/env.py`.
- **Logging**: Configured via `src/conf/logging.conf`.
- **External Services**: Azure Blob and Cosmos DB integrations in `src/infrastructure/azure_blob/` and `src/infrastructure/cosmos/`.
- **Kubernetes**: Manifests in `k8s/` for each environment (dev, prod, etc.).

## Examples
- To add a new API route: create a controller in `src/controller/`, update routing in `src/infrastructure/routes.py`.
- To add a new business logic module: implement in `src/core/`, expose via a service in `src/service/`.
- For new integrations: add to `src/infrastructure/` and configure as needed.
- When implementing features that interact with LLMs or prompt management, use context7 or similar strategies to handle large context windows, chunking, or summarization, as supported by dependencies in `requirements.txt`.

## References
- See `README.md` for high-level project info.
- See `Makefile`, `run.sh`, and `Jenkinsfile` for automation and workflow details.
- See `src/conf/` and `src/infrastructure/` for configuration and integration patterns.
