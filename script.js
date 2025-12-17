document.addEventListener("DOMContentLoaded", () => {
    const chatWindow = document.getElementById("chat-window");
    const chatForm = document.getElementById("chat-form");
    const userInput = document.getElementById("user-input");

    // --- The Chatbot's Knowledge Base ---
    // Keywords are checked in order. The first match will be used.
    const responses = {
        "hello": "Hi there! How can I help you with NaijaFlow today?",
        "what is naijaflow": "NaijaFlow is a resilient, async-first Python framework for orchestrating complex workflows, like AI pipelines.",
        "resilience": "NaijaFlow provides resilience with the `@no_gree` decorator, which automatically retries failed tasks with exponential backoff.",
        "no gree": "The `@no_gree` decorator provides resilience. 'No gree' is Nigerian Pidgin for 'I refuse to quit!'",
        "features": "Key features are Resilience ('No Gree'), Data Validation ('Strict Papers'), and State Isolation ('The Danfo Model').",
        "state isolation": "When a workflow branches, the local state ('passengers') is deep-copied, ensuring parallel paths don't interfere with each other.",
        "danfo": "The 'Danfo Model' is our metaphor for state isolation. Just like passengers in different buses, data in parallel branches are kept separate.",
        "papers": "'Strict Papers' refers to our built-in data validation using Pydantic models. It ensures data integrity at each step.",
        "help": "You can ask me about NaijaFlow's features, resilience, state isolation, or data validation ('papers').",
        "bye": "Goodbye! Happy building with NaijaFlow!",
    };

    const defaultResponse = "I'm not sure I understand. You can ask for 'help' to see what I know.";

    // Function to add a message to the chat window
    function addMessage(sender, text) {
        const messageElement = document.createElement("div");
        messageElement.classList.add("message", sender === "bot" ? "bot-message" : "user-message");
        messageElement.textContent = text;
        chatWindow.appendChild(messageElement);
        chatWindow.scrollTop = chatWindow.scrollHeight; // Auto-scroll to the latest message
    }

    // Function to get the bot's response
    function getBotResponse(userText) {
        const lowerCaseText = userText.toLowerCase();
        for (const keyword in responses) {
            if (lowerCaseText.includes(keyword)) {
                return responses[keyword];
            }
        }
        return defaultResponse;
    }

    // Handle form submission
    chatForm.addEventListener("submit", (event) => {
        event.preventDefault(); // Prevent page reload
        const userText = userInput.value.trim();

        if (userText) {
            addMessage("user", userText);
            userInput.value = ""; // Clear the input field

            // Simulate bot thinking
            setTimeout(() => {
                const botText = getBotResponse(userText);
                addMessage("bot", botText);
            }, 500); // 0.5 second delay
        }
    });

    // Initial greeting from the bot
    addMessage("bot", "Hello! I'm the NaijaFlow support bot. How can I help you?");
});
