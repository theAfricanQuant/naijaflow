# 🚌 NaijaFlow

**A resilient, async-first Python framework for orchestrating complex workflows.**

<p align="center">

  [![Python Version](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/)
  [![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
  [![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
  [![Tests](https://img.shields.io/badge/tests-pytest-orange.svg)](https://pytest.org)

</p>

NaijaFlow helps you build robust AI Agents and data processing pipelines by addressing common challenges like transient failures, data integrity, and state management in parallel execution paths. It combines a simple, intuitive API with powerful, built-in features for resilience and data validation.

The library's identity is built around Nigerian and industrial metaphors to make its core concepts more memorable and intuitive.

---

## 📚 Table of Contents

- [Core Concepts & Metaphors](#-core-concepts--metaphors)
- [✨ Key Features](#-key-features)
  - [💪 Resilience: "No Gree"](#-resilience-no-gree)
  - [📜 Strict Contracts: "Strict Papers"](#-strict-contracts-strict-papers)
  - [🔀 State Isolation: "The Danfo Model"](#-state-isolation-the-danfo-model)
- [🚀 Getting Started](#-getting-started)
  - [Installation](#installation)
  - [Usage Example](#usage-example-content-moderation-pipeline)
- [🛠️ Development](#️-development)
  - [Running Tests](#running-tests)
  - [Code Style](#code-style)
- [©️ License](#️-license)

---

## 🧠 Core Concepts & Metaphors

| Metaphor         | Concept               | Description                                                                                                                              |
| ---------------- | --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| 🛣️ **Expressway**   | The Workflow/Flow     | The main orchestrator that defines the overall path and directs the flow of execution from start to finish.                                |
| ✅ **Checkpoint**   | A Task/Node           | A single, atomic unit of work within the workflow. Each step in the process is a `Checkpoint`.                                             |
| 🚌 **Vehicle**      | The State Container   | An object that carries data through the `Expressway`. It holds both global and local state.                                                |
| 📦 **Cargo**        | Global State          | Data held within the `Vehicle` that is shared across *all* branches and checkpoints. Ideal for database connections or API clients.        |
| 🧑‍🤝‍🧑 **Passengers**   | Local State           | Data within the `Vehicle` that is specific to a single execution path. It is deep-copied when the workflow branches, ensuring isolation. |
| 📄 **Papers**       | Data Contracts        | The expected schema for the `Passengers` (local state) at a given `Checkpoint`, enforced by Pydantic.                                      |


---

## ✨ Key Features

### 💪 Resilience: "No Gree"
"No Gree" is Nigerian Pidgin for "I refuse" or "I won't quit." This principle embodies the framework's built-in resilience. The `@no_gree` decorator provides automatic retries with exponential backoff to any `process` method, ensuring that your workflow doesn't fail due to transient issues like network hiccups.

```python
from naijaflow import Checkpoint, no_gree

class FlakyAPICheck(Checkpoint):
    @no_gree(retries=3, base_delay=1.0)
    async def process(self, papers):
        # This code will be attempted up to 3 times before failing.
        return await call_external_api(papers)
```

### 📜 Strict Contracts: "Strict Papers"
Just as officials check for "papers" (documents) at a checkpoint, our framework validates data contracts at the entry of every task. By defining a `PassengerManifest` (a Pydantic `BaseModel`), NaijaFlow automatically validates the local state (`passengers`). If validation fails, the process is halted immediately, preventing corrupted data from propagating through your workflow.

```python
from pydantic import BaseModel
from naijaflow import Checkpoint

class UserData(BaseModel):
    user_id: int
    content: str

class ProcessUserData(Checkpoint):
    PassengerManifest = UserData

    async def process(self, papers: UserData):
        # `papers` is now a validated Pydantic model instance.
        print(f"Processing content for user {papers.user_id}")
```

### 🔀 State Isolation: "The Danfo Model"
When a workflow branches into parallel paths, the local state (`passengers`) is deep-copied for each new branch. This creates fully isolated contexts, allowing parallel branches to execute without the risk of corrupting each other's state. The global `cargo`, however, remains a shared reference across all branches.

---

## 🚀 Getting Started

### Installation

The project supports **Python 3.13** and newer and uses `uv` for dependency management.

#### Prerequisite: Installing uv

First, you need to install `uv`. Open your terminal and run the appropriate command for your operating system:

**macOS / Linux:**
```shell
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows (PowerShell):**
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

#### Installing NaijaFlow

To install the library from a local clone of this repository, run:
```bash
uv pip install .
```

For development, which includes testing dependencies like `pytest`, install the `dev` extras:
```bash
uv pip install ".[dev]"
```

### Usage Example: Content Moderation Pipeline

Here is a complete example of a pipeline that checks for toxicity and PII in parallel.

```python
import asyncio
import random
from naijaflow import Checkpoint, Expressway, no_gree

# 1. Define the steps in your workflow
class IngestionCheckpoint(Checkpoint):
    async def process(self, papers):
        self.send_to("toxicity_check") # Branch 1
        self.send_to("pii_check")      # Branch 2

class ToxicityCheckCheckpoint(Checkpoint):
    _fail_count = 0
    @no_gree(retries=3, base_delay=0.1)
    async def process(self, papers):
        # Simulate a flaky API that fails twice
        if self._fail_count < 2:
            self._fail_count += 1
            raise ValueError("Toxicity service unavailable")
        self.send_to("publish_desk", payload={"toxicity_score": 0.95})

class PIICheckCheckpoint(Checkpoint):
    async def process(self, papers):
        has_pii = "email" in papers.get("content", "")
        self.send_to("publish_desk", payload={"has_pii": has_pii})

class PublishDeskCheckpoint(Checkpoint):
    # This receives results from both branches in separate Vehicles
    async def process(self, papers):
        print(f"Publish desk received passengers: {papers}")

async def main():
    # 2. Build the Expressway (link the checkpoints)
    start = IngestionCheckpoint()
    publish_desk = PublishDeskCheckpoint()
    start.link("toxicity_check", ToxicityCheckCheckpoint()).link("publish_desk", publish_desk)
    start.link("pii_check", PIICheckCheckpoint()).link("publish_desk", publish_desk)

    # 3. Run the Expressway
    expressway = Expressway(start_checkpoint=start)
    initial_passengers = {"content": "This content has an email@example.com"}
    await expressway.go(
        initial_cargo={"api_key": "SECRET"},
        initial_passengers=initial_passengers
    )

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 🛠️ Development

### Running Tests
The project uses `pytest` for testing. After installing the development dependencies, you can run the complete test suite with:

```bash
uv run test
# or directly with pytest
pytest
```

### Code Style
This project follows modern Python standards. We encourage the use of automated formatters like `black` or `ruff format` to maintain a consistent style.

---

## ©️ License

This project is licensed under the **MIT License**. You can find the license text in the `pyproject.toml` file.
