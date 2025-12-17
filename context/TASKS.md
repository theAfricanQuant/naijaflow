# NaijaFlow: Development Tasks

This document outlines the step-by-step tasks for building the NaijaFlow library, following a Test-Driven Development (TDD) approach as specified in the PRD.

## Milestone 1: Core Framework Implementation

- [x] **Task 1: Project Scaffolding & Dependencies**
    - Create the project structure: `src/naijaflow`, `tests`, `examples`.
    - Create `pyproject.toml` with `pydantic` as a dependency and configure `uv` as the package manager.
    - Create an empty `src/naijaflow/__init__.py` and `src/naijaflow/core.py`.
    - Create an empty `tests/test_core.py`.

- [x] **Task 2: State Management (`Vehicle`)**
    - **Test:** In `tests/test_core.py`, write a test (`test_vehicle_divert_isolates_passengers`) to verify that the `Vehicle.divert()` method:
        - Creates a new `Vehicle` instance.
        - Deep-copies the `passengers` data, ensuring the original is not modified.
        - Maintains the *same* reference for the `cargo` object (global state is not copied).
        - Generates a new, unique `plate_number`.
    - **Code:** Implement the `Vehicle` class in `src/naijaflow/core.py` to make the test pass.

- [x] **Task 3: Data Validation (`Checkpoint.check_papers`)**
    - **Test:** In `tests/test_core.py`, write a test (`test_check_papers_raises_validation_error`) where a `Checkpoint` has a `PassengerManifest` (a Pydantic model). The test should assert that `pytest.raises(ValidationError)` is successful when `check_papers` is called with a `Vehicle` containing invalid `passengers` data.
    - **Code:** Implement the `Checkpoint` class in `src/naijaflow/core.py` with the `PassengerManifest` class variable and the `check_papers` method.

- [x] **Task 4: Resilience (`@no_gree` Decorator)**
    - **Test:** In `tests/test_core.py`, write a test (`test_no_gree_retries_on_failure`) for a function decorated with `@no_gree(retries=3)`.
        - The function should raise an exception.
        - Use a mock or a simple counter to verify the function is called exactly 3 times.
        - Assert that the exception is ultimately re-raised after the final attempt.
    - **Code:** Implement the `no_gree` decorator in `src/naijaflow/core.py`.

- [x] **Task 5: Workflow Orchestration (`Expressway` & `Checkpoint`)**
    - **Test:** Write an end-to-end test (`test_expressway_state_isolation_on_branching`) in `tests/test_core.py`.
        - Create an `IngestionCheckpoint` that branches to `ToxicityCheckCheckpoint` and `PIICheckCheckpoint`.
        - The downstream checkpoints should modify the `passengers` state. Use a simple list or dict to capture the final state from each branch.
        - The test must assert that the state from the toxicity branch is separate and does not affect the state in the PII branch.
    - **Code:** Implement the full logic for `Checkpoint` (`_operate`, `link`, `send_to`) and `Expressway` (`go`) in `src/naijaflow/core.py` to make the test pass. Implement the `Movement` NamedTuple and `log_gist` function as well.

## Milestone 2: API, Documentation & Examples

- [x] **Task 6: Finalize Public API**
    - **Code:** Update `src/naijaflow/__init__.py` to publicly export the core components: `Checkpoint`, `Expressway`, `Vehicle`, `no_gree`, and `log_gist`.

- [x] **Task 7: Create Example Application**
    - **Code:** Create `examples/content_moderation.py`. This script should implement the content moderation pipeline described in the PRD. It should be a runnable example that demonstrates branching, state isolation, and resilience.

- [x] **Task 8: Write Documentation**
    - **Code:** Create `README.md` with the following sections:
        - **Introduction:** What is NaijaFlow?
        - **Core Concepts:** Explain the metaphors (Expressway, Checkpoint, Vehicle, etc.).
        - **Key Features:** Highlight "No Gree" (Resilience) and "Strict Papers" (Validation).
        - **Installation:** Instructions using `pip`.
        - **Usage Example:** A complete, copy-pasteable code block from the content moderation example.
        - **License.**

- [x] **Task 9: Final Review**
    - Review all files for code quality, docstrings, and type hints.
    - Ensure all tasks are complete and the library meets the PRD requirements.
