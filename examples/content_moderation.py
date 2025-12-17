import asyncio
import random

from naijaflow import Checkpoint, Expressway, no_gree

# --- 1. Define Checkpoints ---

class IngestionCheckpoint(Checkpoint):
    """Starts the workflow by branching to parallel checks."""
    async def process(self, papers):
        print(f"-> Ingesting content: '{papers['content']}'")
        self.send_to("toxicity_check")
        self.send_to("pii_check")
        return papers

class ToxicityCheckCheckpoint(Checkpoint):
    """
    A simulated, flaky API call to check for toxicity.
    The @no_gree decorator will handle retries.
    """
    _fail_count = 0

    @no_gree(retries=3, base_delay=0.1)
    async def process(self, papers):
        print("   -> Checking for toxicity...")
        await asyncio.sleep(random.uniform(0.1, 0.2))

        # Simulate a transient failure that occurs twice
        if ToxicityCheckCheckpoint._fail_count < 2:
            ToxicityCheckCheckpoint._fail_count += 1
            raise ValueError("Toxicity service unavailable")

        score = 0.95
        print(f"   <- Toxicity check complete. Score: {score}")
        self.send_to("publish_desk", payload={"toxicity_score": score})
        return papers

class PIICheckCheckpoint(Checkpoint):
    """A simulated check for Personally Identifiable Information."""
    async def process(self, papers):
        print("   -> Checking for PII...")
        await asyncio.sleep(random.uniform(0.1, 0.2))
        has_pii = "email" in papers.get("content", "")
        print(f"   <- PII check complete. Found PII: {has_pii}")
        self.send_to("publish_desk", payload={"has_pii": has_pii})
        return papers

class PublishDeskCheckpoint(Checkpoint):
    """
    A final checkpoint that receives the results from the parallel branches
    and makes a decision. It will be run twice, once for each branch.
    """
    async def process(self, papers):
        print(f"-> Publish desk received vehicle with passengers: {papers}")
        
        if papers.get("toxicity_score", 0) > 0.8:
            print("   DECISION: REJECTED due to high toxicity.")
        elif papers.get("has_pii", False):
            print("   DECISION: REJECTED due to PII.")
        else:
            print("   DECISION: APPROVED for publishing.")
        return papers


async def main():
    print("--- Starting Content Moderation Workflow ---")

    # --- 2. Build the Expressway (Workflow Graph) ---
    start = IngestionCheckpoint()
    publish_desk = PublishDeskCheckpoint()

    # Link the checkpoints together to define the flow
    start.link("toxicity_check", ToxicityCheckCheckpoint()).link("publish_desk", publish_desk)
    start.link("pii_check", PIICheckCheckpoint()).link("publish_desk", publish_desk)

    # --- 3. Run the Expressway ---
    expressway = Expressway(start)

    initial_passengers = {"content": "This is some user content with an email@example.com"}
    initial_cargo = {"api_key": "SECRET_API_KEY"} # Global state

    await expressway.go(
        initial_cargo=initial_cargo,
        initial_passengers=initial_passengers,
    )

    print("\n--- Workflow Complete ---")


if __name__ == "__main__":
    asyncio.run(main())
