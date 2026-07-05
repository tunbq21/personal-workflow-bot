# AI Brain (LangGraph)

## Overview

The `brain` component manages the conversational flow, maintains the chat context, processes user messages, determines intents, extracts task data, and decides the next step to execute.

## State Definition

The state is maintained via `AgentState` which contains:

- `messages`: List of conversational messages (`BaseMessage`).
- `extracted_data`: Dictionary mapping extracted details from tasks:
  - `task_name`: Name of the task or appointment.
  - `deadline`: Date and time deadline for completion.
  - `priority`: Priority of the task (High, Medium, Low).
  - `note`: Additional notes.
- `next_step`: Router decision state (`"save_task"`, `"respond"`, `"chat"`).

## Node Structure

```text
       +-----------------------+
       |   User Input Message  |
       +-----------+-----------+
                   |
                   v
     +-------------+-------------+
     |  intent_recognition_node  |
     +-------------+-------------+
                   |
         [Route by next_step]
         /         |         \
        /          |          \
       v           v           v
  +--------+  +--------+  +--------+
  |  save  |  | general|  | respond|
  |  task  |  |  chat  |  |  node  |
  +--------+  +--------+  +--------+
```

1. **`intent_recognition_node`**:
   - Sends the conversational history to the configured LLM.
   - Instructs the LLM using a structured system prompt to analyze the user's intent.
   - Outputs:
     - `next_step`: `"save_task"` (if intent is to schedule/add task/note) or `"chat"` (for chitchat/general QA).
     - `extracted_data`: JSON payload containing parsed task details if intent is `"save_task"`.
2. **`save_task_node`**:
   - Ingests the parsed `extracted_data`.
   - Logs the payload. (In Phase 3, this node triggers the n8n webhook tool).
   - Directs to `respond_node` to confirm the action.
3. **`general_chat_node`**:
   - Generates a friendly chitchat response using the LLM.
   - Directs to `respond_node` to reply to the user.

## Configuration

- `LLM_PROVIDER`: The LLM model provider (`gemini`, `openai`, etc.).
- `LLM_MODEL`: The specific model name.
