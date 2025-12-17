# NaijaFlow: Product Requirements Document (PRD)


## 0. Prime Directive

you will not PROCEED with any task if you have questions. Please as and verify any concerns. Only proceed when you are clear as to what you need to do.

## 1. Overview

**NaijaFlow** is a resilient, async-first Python framework for orchestrating complex, multi-step workflows, with a specific focus on building robust AI Agents and data processing pipelines.

It addresses the common challenges in workflow orchestration: handling transient failures, ensuring data integrity between steps, and managing state across parallel execution paths. It achieves this by combining a simple, intuitive API with powerful, built-in features for resilience and data validation.

The library's identity is built around Nigerian and industrial metaphors to make its core concepts more memorable and intuitive.

## 2. Core Philosophy & Metaphors

The design of NaijaFlow is guided by three core principles, each represented by a distinct metaphor.

| Metaphor         | Concept               | Description                                                                                                                              |
| ---------------- | --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| **Expressway**   | The Workflow/Flow     | The main orchestrator that defines the overall path and directs the flow of execution from start to finish.                                |
| **Checkpoint**   | A Task/Node           | A single, atomic unit of work within the workflow. Each step in the process is a `Checkpoint`.                                             |
| **Vehicle**      | The State Container   | An object that carries data through the `Expressway`. It holds both global and local state.                                                |
| **Cargo**        | Global State          | Data held within the `Vehicle` that is shared across *all* branches and checkpoints. Ideal for database connections, API clients, or configs. |
| **Passengers**   | Local State           | Data within the `Vehicle` that is specific to a single execution path. It is deep-copied when the workflow branches, ensuring isolation. |
| **Papers**       | Data Contracts        | The expected schema for the `Passengers` (local state) at a given `Checkpoint`, enforced by Pydantic.                                      |

### 2.1. Resilience: "No Gree"

- **Concept**: "No Gree" is Nigerian Pidgin for "I refuse" or "I won't quit." This principle embodies the framework's built-in resilience.
- **Implementation**: Workflows should not fail due to transient issues like network hiccups or temporary API unavailability. The `@no_gree` decorator provides automatic retries with exponential backoff to any `process` method within a `Checkpoint`, ensuring that tasks are given multiple chances to succeed before failing the entire flow.

### 2.2. Contracts: "Strict Papers"

- **Concept**: Just as officials check for "papers" (documents) at a checkpoint, our framework validates data contracts at the entry point of every task.
- **Implementation**: Each `Checkpoint` can define a `PassengerManifest` (a Pydantic `BaseModel`). Before the `process` method is executed, the `passengers` data is automatically validated against this manifest. If the validation fails, the process is halted immediately, preventing corrupted or invalid data from propagating through the workflow. This enforces strict data integrity.

### 2.3. Isolation: "The Danfo Model"

- **Concept**: A "Danfo" is a type of commercial bus common in Lagos. When a route splits, passengers may transfer to different Danfos to go to different destinations. The key is that what happens in one bus does not affect another.
- **Implementation**: When a `Checkpoint` triggers multiple downstream routes (branching), the `Vehicle`'s local state (`passengers`) is deep-copied for each new branch. This creates fully isolated contexts, allowing parallel branches to execute without the risk of overwriting or corrupting each other's state. The global `cargo`, however, remains a shared reference across all branches.

## 3. Functional Requirements (V1.0)

### 3.1. Core Components

- **`Checkpoint` Class**:
    - Must be a generic base class that users can subclass to define custom logic.
    - Must contain an async `process` method for core business logic.
    - Must provide a `check_papers` method for automatic Pydantic validation.
    - Must include a `send_to(route_name, payload)` method to define the next step(s).
    - Must provide a `link(route_name, next_checkpoint)` method for building the workflow graph.

- **`Expressway` Class**:
    - Must be the main entry point for executing a workflow.
    - Must have a `go(initial_cargo, initial_passengers)` method to start the execution.
    - Must manage the queue of `(Checkpoint, Vehicle)` pairs to process.

- **`Vehicle` Class**:
    - Must be a generic data class containing `cargo` (global state) and `passengers` (local state).
    - Must have a `divert(new_passengers_data)` method that returns a new `Vehicle` instance with a deep-copied and updated `passengers` state, and a unique `plate_number` for traceability.

### 3.2. Core Features

- **Async First**: All I/O-bound operations, especially the `process` method of a `Checkpoint` and the main `Expressway.go` loop, must be asynchronous (`async/await`).
- **Resilience Decorator (`@no_gree`)**: A decorator that wraps the `process` method to provide configurable retries with exponential backoff.
- **Pydantic Validation**: Automatic, built-in validation of the `passengers` data against a `PassengerManifest` defined on the `Checkpoint`.
- **Logging**: Simple, structured logging for key events (`ENTER`, `EXIT`, `RETRY`, `WAHALA` - error) to provide visibility into the workflow's execution.

## 4. Use Case Example: Content Moderation Pipeline

A user wants to build a pipeline that ingests a piece of user-generated content, checks it for toxicity and PII (Personally Identifiable Information) in parallel, and then makes a publishing decision.

1.  **Start (`IngestionCheckpoint`)**: Receives the content and places it in the `passengers` state.
2.  **Branch**: The `IngestionCheckpoint` calls `send_to()` twice, creating two parallel paths.
    - Path A (`ToxicityCheckCheckpoint`): An API call is made to a toxicity detection model. The `@no_gree` decorator ensures this API call is retried if it fails. The `passengers` for this branch are updated with a `toxicity_score`.
    - Path B (`PIICheckCheckpoint`): A different service is called to scan for PII. This also runs with `@no_gree`. The `passengers` for this branch are updated with `has_pii: True`.
3.  **Converge (`PublishDeskCheckpoint`)**: Both branches forward their `Vehicle` to this final checkpoint. It receives two separate `Vehicle` instances. Based on the now-distinct `passengers` data from each, it makes a final decision to publish or reject the content.

This example demonstrates state isolation (the toxicity score does not leak into the PII check branch), resilience, and a clear, multi-step flow.

## 5. Out of Scope for V1.0

-   Distributed execution across multiple machines or processes.
-   Persistent state (all workflows are in-memory).
-   A visual UI or dashboard for monitoring flows.
-   Complex control flow patterns like joins or loops that depend on the aggregated state of multiple branches.

## 6. Coding Standard
- use python
- The layout of the library looks like this:

├── context
│   └── PRD.md
├── pyproject.toml
├── README.md
├── src
│   └── naijaflow
│       ├── __init__.py
│       └── py.typed
└── uv.lock

- Use TDD. Write tests before each task
- do not mock. Use SOLID best practices.
- We will be using pytest (`uv run pytest`) to test
- Add type hints
