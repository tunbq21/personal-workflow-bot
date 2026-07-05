# Documentation

The `docs` directory stores technical documentation for the `ai-service` workspace. It helps developers understand the architecture, components, APIs, operations, and development workflow of the AI assistant's brain.

## Structure

- `architecture/`: system overview, data flow, sequence flow, and designs that involve multiple components.
- `components/`: documentation for individual components or services (e.g., `brain.md` for LangGraph state machine, `database.md` for MongoDB Atlas).
- `development/`: local setup, running the project, tests, coding conventions, and workflow.

## Writing Rules

- Use `kebab-case.md` for filenames, for example `local-setup.md`.
- Put each document in the folder that best matches its main topic.
- Keep documents short, clear, and maintainable.
- When code changes, update the related documentation in the same pull request.
