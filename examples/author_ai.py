import asyncio
import os
from typing import Dict
from openai import AsyncOpenAI
from dotenv import load_dotenv

from naijaflow import Checkpoint, Expressway, no_gree

# --- Setup: Load API Key and Initialize OpenAI Client ---
load_dotenv()
aclient = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# --- Agent 1: The Outliner ---
class OutlineGeneratorCheckpoint(Checkpoint):
    """
    This agent takes a topic and generates a list of section titles for an article.
    """
    @no_gree(retries=3, base_delay=2.0)
    async def process(self, papers: Dict) -> None:
        topic = papers['topic']
        print(f"🧠 Agent 'Outliner' is generating an outline for: {topic}")

        response = await aclient.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a blog post outliner. Generate a list of 3-5 relevant section titles for a blog post. Respond with each title on a new line, and nothing else."},
                {"role": "user", "content": topic},
            ]
        )
        outline = [line for line in response.choices[0].message.content.strip().split('\n') if line]
        print(f"📝 Outline generated: {outline}")

        # For each section in the outline, create a new parallel drafting agent
        for section_title in outline:
            payload = {
                "topic": topic,
                "section_title": section_title
            }
            self.send_to("draft_section", payload=payload)


# --- Agent 2: The Drafter (Runs in Parallel) ---
class SectionDrafterCheckpoint(Checkpoint):
    """
    This agent receives a single section title and writes the content for it.
    There will be one instance of this agent running for each section.
    """
    @no_gree(retries=3, base_delay=2.0)
    async def process(self, papers: Dict) -> None:
        topic = papers['topic']
        section_title = papers['section_title']
        print(f"✍️  Agent 'Drafter' is writing section: {section_title}")

        response = await aclient.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": f"You are a blog post writer. Write a 2-3 paragraph section for a blog post on the topic '{topic}'. The section title is '{section_title}'. Respond only with the content of the section."},
                {"role": "user", "content": section_title},
            ]
        )
        draft_content = response.choices[0].message.content.strip()
        print(f"   -> Finished drafting: {section_title}")

        # Send the completed draft to the final editor agent
        payload = {
            "draft": {
                "title": section_title,
                "content": draft_content
            }
        }
        self.send_to("edit_and_assemble", payload=payload)


# --- Agent 3: The Editor (The Convergence Point) ---
class EditorCheckpoint(Checkpoint):
    """
    This agent collects all the drafted sections, assembles them,
    adds a title, and prints the final article.
    """
    async def process(self, papers: Dict) -> None:
        # This agent is called for each completed draft. We need to collect them.
        # We use a shared list in the `cargo` to safely collect drafts from parallel branches.
        
        draft = papers['draft']
        print(f"🧐 Agent 'Editor' received draft for: {draft['title']}")
        
        # Use a lock to prevent race conditions when updating the shared list
        async with self.cargo['lock']:
            self.cargo['final_article']['drafts'].append(draft)
            print(f"   -> Drafts collected: {len(self.cargo['final_article']['drafts'])}/{self.cargo['final_article']['total_sections']}")

            # If all drafts are collected, perform the final edit
            if len(self.cargo['final_article']['drafts']) == self.cargo['final_article']['total_sections']:
                await self.final_assembly()

    @no_gree(retries=2, base_delay=2.0)
    async def final_assembly(self):
        print("\n✨ All drafts received! Assembling final article...")
        
        topic = self.cargo['topic']
        # Note: The order might not be preserved, but for this example, we assemble as-is.
        full_draft_text = "\n\n".join([f"## {d['title']}\n{d['content']}" for d in self.cargo['final_article']['drafts']])

        response = await aclient.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[
                {"role": "system", "content": "You are a master editor. You will be given a topic and a full draft. Your job is to write a compelling, single title for the blog post and then present the full article, ensuring smooth transitions. Respond with the title on the first line, then the full article content."},
                {"role": "user", "content": f"TOPIC: {topic}\n\nDRAFT:\n{full_draft_text}"},
            ]
        )
        final_article = response.choices[0].message.content.strip()

        print("\n\n--- 📰 FINAL ARTICLE ---")
        print(final_article)
        print("--- 🏁 Authoring Complete ---")


# A small helper to get the outline size for the Editor to know when it's done
class OutlineInterceptor(OutlineGeneratorCheckpoint):
    async def process(self, papers: Dict):
        # First, call the original outline generator logic
        await super().process(papers)
        
        # After it runs, self._traffic contains the list of sections to be drafted.
        # We can now tell the Editor how many drafts to expect.
        num_sections = len(self._traffic)
        self.cargo['final_article']['total_sections'] = num_sections


async def main():
    # 1. Define the workflow graph
    start = OutlineInterceptor() # Use our interceptor to count the sections
    drafter = SectionDrafterCheckpoint()
    editor = EditorCheckpoint()

    # Link the checkpoints: Outline -> Draft -> Edit
    start.link("draft_section", drafter).link("edit_and_assemble", editor)
    
    # 2. Define Cargo (Global State)
    # The lock is crucial for safely updating the drafts list from parallel agents
    initial_cargo = {
        "topic": "The Rise of AI Agents in Modern Software",
        "lock": asyncio.Lock(),
        "final_article": {
            "drafts": [],
            "total_sections": 0
        }
    }
    
    # 3. Define Passengers (Initial Local State)
    initial_passengers = {
        "topic": initial_cargo['topic']
    }

    # 4. Run it!
    expressway = Expressway(start)
    await expressway.go(initial_cargo, initial_passengers)


if __name__ == "__main__":
    asyncio.run(main())
