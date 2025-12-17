import asyncio
import pytest
from pydantic import BaseModel, ValidationError

from naijaflow.core import Checkpoint, Expressway, Vehicle, no_gree


def test_vehicle_divert_isolates_passengers():
    """
    Verify that Vehicle.divert() creates a new vehicle with isolated local state (passengers)
    but shares the global state (cargo).
    """
    # 1. Setup
    initial_cargo = {"db_conn": "shared_connection"}
    initial_passengers = {"data": {"nested_key": "original_value"}, "id": 1}
    
    initial_vehicle = Vehicle(
        cargo=initial_cargo,
        passengers=initial_passengers,
        plate_number="Root"
    )

    # 2. Action
    update_payload = {"status": "processed"}
    diverted_vehicle = initial_vehicle.divert(update_payload)

    # 3. Assertions
    assert diverted_vehicle is not initial_vehicle
    assert diverted_vehicle.plate_number != "Root"
    assert diverted_vehicle.plate_number.startswith("Root.")

    assert diverted_vehicle.cargo is initial_vehicle.cargo
    assert diverted_vehicle.passengers is not initial_vehicle.passengers
    
    assert diverted_vehicle.passengers["status"] == "processed"
    assert diverted_vehicle.passengers["id"] == 1

    diverted_vehicle.passengers["data"]["nested_key"] = "modified_value"
    assert initial_vehicle.passengers["data"]["nested_key"] == "original_value"


class Papers(BaseModel):
    content: str
    user_id: int


class ValidationCheckpoint(Checkpoint):
    PassengerManifest = Papers


def test_check_papers_raises_validation_error():
    """
    Verify that check_papers() raises a Pydantic ValidationError for invalid passenger data.
    """
    checkpoint = ValidationCheckpoint()
    invalid_passengers = {"content": "This is a test post."}
    vehicle_with_bad_papers = Vehicle(cargo={}, passengers=invalid_passengers)

    with pytest.raises(ValidationError):
        checkpoint.check_papers(vehicle_with_bad_papers)


def test_check_papers_returns_valid_model():
    """
    Verify that check_papers() returns a Pydantic model instance for valid data.
    """
    checkpoint = ValidationCheckpoint()
    valid_passengers = {"content": "This is a valid post.", "user_id": 123}
    vehicle_with_good_papers = Vehicle(cargo={}, passengers=valid_passengers)

    validated_papers = checkpoint.check_papers(vehicle_with_good_papers)
    assert isinstance(validated_papers, Papers)
    assert validated_papers.user_id == 123


@pytest.mark.asyncio
async def test_no_gree_retries_on_failure():
    """
    Verify that the @no_gree decorator retries a failing async function.
    """
    call_count = []
    class FlakyCheckpoint(Checkpoint):
        @no_gree(retries=3, base_delay=0.01)
        async def process(self, papers):
            call_count.append(1)
            raise ValueError("Service unavailable")

    checkpoint = FlakyCheckpoint()
    with pytest.raises(ValueError, match="Service unavailable"):
        await checkpoint.process(papers={})

    assert len(call_count) == 3


# --- E2E Test Setup ---
results_sink = []

class IngestionCheckpoint(Checkpoint):
    async def process(self, papers):
        self.send_to("toxicity_check")
        self.send_to("pii_check")
        return papers

class ToxicityCheckCheckpoint(Checkpoint):
    async def process(self, papers):
        self.send_to("publish_desk", payload={"toxicity_score": 0.95})
        return papers

class PIICheckCheckpoint(Checkpoint):
    async def process(self, papers):
        self.send_to("publish_desk", payload={"has_pii": True})
        return papers

class PublishDeskCheckpoint(Checkpoint):
    async def process(self, papers):
        results_sink.append(dict(papers))
        return papers

@pytest.mark.asyncio
async def test_expressway_state_isolation_on_branching():
    """
    E2E test to verify that local state (`passengers`) is isolated across
    parallel branches in a workflow.
    """
    results_sink.clear()

    # 1. Define the workflow graph
    start = IngestionCheckpoint()
    publish_desk = PublishDeskCheckpoint()
    
    start.link("toxicity_check", ToxicityCheckCheckpoint()).link("publish_desk", publish_desk)
    start.link("pii_check", PIICheckCheckpoint()).link("publish_desk", publish_desk)

    # 2. Create the orchestrator and run the flow
    expressway = Expressway(start)
    initial_passengers = {"content": "some user generated text"}
    await expressway.go(initial_cargo={"api_key": "secret"}, initial_passengers=initial_passengers)

    # 3. Assertions
    assert len(results_sink) == 2

    results_sink.sort(key=lambda p: "toxicity_score" in p, reverse=True)
    toxicity_result, pii_result = results_sink[0], results_sink[1]

    # Check toxicity branch result: has score, does not have pii
    assert toxicity_result["toxicity_score"] == 0.95
    assert "has_pii" not in toxicity_result
    assert toxicity_result["content"] == "some user generated text"

    # Check PII branch result: has pii, does not have score
    assert pii_result["has_pii"] is True
    assert "toxicity_score" not in pii_result
    assert pii_result["content"] == "some user generated text"
