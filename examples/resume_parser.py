import asyncio
from typing import List

from pydantic import BaseModel, Field

from naijaflow import Checkpoint, Expressway, no_gree

# --- Step 1: Designing the `Checkpoints` 🚌 ---

# A. ResumeIngestionCheckpoint
class ResumeIngestionCheckpoint(Checkpoint):
    async def process(self, papers):
        print(f"📄 Ingesting resume: {papers['file_path']}")
        self.send_to("extract_text")
        return papers


# B. TextExtractionCheckpoint
class TextExtractionCheckpoint(Checkpoint):
    async def process(self, papers):
        print("🔍 Extracting text from file...")
        # In a real app, you'd use a library like PyPDF2 here.
        # For this example, we'll just mock the text content.
        mock_text = "John Doe, software engineer with 10 years of experience in Python, SQL, and AWS."
        print("  -> Text extracted successfully.")
        self.send_to("parse_entities", payload={"resume_text": mock_text})
        return papers


# C. EntityParsingCheckpoint (The Core AI Step)
# Define our "Strict Papers" contract for the parsed data
class ParsedResume(BaseModel):
    name: str
    experience_years: int = Field(alias="experience")
    skills: List[str]


class EntityParsingCheckpoint(Checkpoint):
    # This checkpoint expects its output to be validated against this model later
    _fail_count = 0

    @no_gree(retries=3, base_delay=0.5)
    async def process(self, papers):
        print("🤖 Calling AI service to parse entities...")

        # Simulate a flaky API call
        if self._fail_count < 2:
            self._fail_count += 1
            raise ConnectionError("AI service is temporarily down")

        # Successful API call returns structured data
        parsed_data = {
            "name": "John Doe",
            "experience": 10,
            "skills": ["Python", "SQL", "AWS"]
        }

        # Now, create a validated Pydantic model
        validated_resume = ParsedResume(**parsed_data)
        print(f"  -> AI parsing successful for {validated_resume.name}")

        # 🚀 BRANCH! Send the same data to two different routes for parallel processing.
        # The payload will be the dictionary version of our Pydantic model.
        branch_payload = validated_resume.model_dump()
        self.send_to("skill_check", payload=branch_payload)
        self.send_to("experience_check", payload=branch_payload)
        return papers


# D. SkillCheckCheckpoint (Parallel Path 1)
class SkillCheckCheckpoint(Checkpoint):
    # 👇 "Strict Papers": Enforce the data contract using our Pydantic model
    PassengerManifest = ParsedResume

    async def process(self, papers: ParsedResume): # `papers` is now a ParsedResume instance!
        print("🛠️  Checking skills...")
        required_skills = set(self.cargo['job_requirements']['skills'])
        candidate_skills = set(papers.skills)

        if required_skills.issubset(candidate_skills):
            print("  -> ✅ Skill check: PASSED")
            self.send_to("decision_desk", payload={"skill_check_passed": True})
        else:
            print("  -> ❌ Skill check: FAILED")
            self.send_to("decision_desk", payload={"skill_check_passed": False})
        return papers


# E. ExperienceCheckCheckpoint (Parallel Path 2)
class ExperienceCheckCheckpoint(Checkpoint):
    PassengerManifest = ParsedResume

    async def process(self, papers: ParsedResume):
        print("📅 Checking experience...")
        min_years = self.cargo['job_requirements']['min_experience']

        if papers.experience_years >= min_years:
            print(f"  -> ✅ Experience check: PASSED ({papers.experience_years} >= {min_years} years)")
            self.send_to("decision_desk", payload={"experience_check_passed": True})
        else:
            print(f"  -> ❌ Experience check: FAILED ({papers.experience_years} < {min_years} years)")
            self.send_to("decision_desk", payload={"experience_check_passed": False})
        return papers


# F. DecisionDeskCheckpoint
class DecisionDeskCheckpoint(Checkpoint):
    async def process(self, papers):
        print(f"🏁 Decision Desk received final result: {papers}")
        return papers


# --- Step 2: Assembling and Running the `Expressway` 🛣️ ---

async def main():
    # 1. Define the workflow graph
    start = ResumeIngestionCheckpoint()
    decision_desk = DecisionDeskCheckpoint()

    # Chain the links together to build the flow
    parser = start.link("extract_text", TextExtractionCheckpoint()).link(
        "parse_entities", EntityParsingCheckpoint()
    )

    # Link the parser's branches to their respective checks and the final desk
    parser.link("skill_check", SkillCheckCheckpoint()).link("decision_desk", decision_desk)
    parser.link("experience_check", ExperienceCheckCheckpoint()).link("decision_desk", decision_desk)


    # 2. Define global state (Cargo) - accessible by ALL checkpoints
    job_requirements = {
        "skills": ["Python", "AWS"],
        "min_experience": 5
    }
    initial_cargo = {
        "job_requirements": job_requirements,
        "openai_api_key": "YOUR_SECRET_KEY"
    }

    # 3. Define local state (Passengers) - the starting data
    initial_passengers = {
        "file_path": "/path/to/john_doe_resume.pdf"
    }

    # 4. Run it!
    expressway = Expressway(start)
    print("--- 🚀 Starting Resume Parsing Workflow ---")
    await expressway.go(initial_cargo, initial_passengers)
    print("--- ✅ Workflow Complete ---")


if __name__ == "__main__":
    asyncio.run(main())
