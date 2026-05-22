class ReadmeGenerator:
    def __init__(self, chatbot_manager):
        self.chatbot = chatbot_manager

    def generate_readme(self, repo_name: str, tech_stack: list, directory_tree: str, 
                        additional_instructions: str = "") -> str:
        """
        Generates a premium README.md document for the codebase using the selected LLM provider.
        """
        tech_stack_str = ", ".join(tech_stack) if tech_stack else "None detected"
        
        system_prompt = (
            "You are a world-class technical writer and developer advocate.\n"
            "Your task is to write a stunning, production-ready, and exhaustive `README.md` "
            "for a repository, using its folder structure, detected technologies, and user requests.\n\n"
            "The README should include:\n"
            "1. Project Title & Catchy Description\n"
            "2. Features (Bulleted list of core functionalities based on folder names and techs)\n"
            "3. Tech Stack Table (Categorized, e.g., Frontend, Backend, Database, Config)\n"
            "4. Project Folder Structure (Annotated folder structure block)\n"
            "5. Detailed Installation & Setup Instructions (Tailored to the languages/frameworks detected, "
            "e.g., venv/pip for Python, npm/yarn for Node.js)\n"
            "6. Usage & Configuration Guide (Explain how to run the project and configure variables)\n"
            "7. License & Credits"
        )
        
        user_prompt = f"""
### Repository Name
{repo_name}

### Detected Tech Stack
{tech_stack_str}

### Repository Directory Structure
```text
{directory_tree}
```

### Additional User Instructions (e.g., specific setup rules, target audience)
{additional_instructions if additional_instructions else "None provided. Use standard best practices."}

Please generate an outstanding, clean, and comprehensive `README.md` file. Ensure the instructions are highly specific to the detected tech stack. Make it look beautiful with clean Markdown typography, tables, and code blocks.
"""
        
        # Use chatbot's LLM query functions to get the README content
        if self.chatbot.api_provider == "gemini":
            return self.chatbot._query_gemini(system_prompt, user_prompt)
        else:
            return self.chatbot._query_ollama(system_prompt, user_prompt)
