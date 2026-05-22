import os
import google.generativeai as genai
import ollama

class ChatbotManager:
    def __init__(self, api_provider="gemini", gemini_key="", gemini_model="gemini-1.5-flash", 
                 ollama_host="http://localhost:11434", ollama_model="llama3"):
        self.api_provider = api_provider.lower()
        self.gemini_key = gemini_key
        self.gemini_model = gemini_model
        self.ollama_host = ollama_host
        self.ollama_model = ollama_model

    def _query_gemini(self, system_prompt: str, user_prompt: str) -> str:
        """Call Google Gemini API."""
        key = self.gemini_key or os.environ.get("GEMINI_API_KEY", "")
        if not key:
            return "Error: Gemini API Key is missing. Please provide it in the Settings panel."
            
        try:
            genai.configure(api_key=key)
            model = genai.GenerativeModel(
                model_name=self.gemini_model,
                system_instruction=system_prompt
            )
            response = model.generate_content(user_prompt)
            return response.text
        except Exception as e:
            return f"Error calling Gemini API: {str(e)}"

    def _query_ollama(self, system_prompt: str, user_prompt: str) -> str:
        """Call local Ollama API."""
        try:
            client = ollama.Client(host=self.ollama_host)
            response = client.chat(
                model=self.ollama_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            return response["message"]["content"]
        except Exception as e:
            return (
                f"Error calling Ollama: {str(e)}\n\n"
                "Please verify that:\n"
                "1. Ollama is running locally on your system (`ollama serve`)\n"
                f"2. The model '{self.ollama_model}' is downloaded (`ollama pull {self.ollama_model}`)\n"
                f"3. The host URL '{self.ollama_host}' is correct."
            )

    def generate_response(self, query: str, context_chunks: list, tech_stack: list, directory_tree: str) -> str:
        """
        Runs the RAG query: combines user query, code context, tech stack, and file tree into a prompt
        and gets the response from the active LLM provider.
        """
        # Format the code context snippets
        context_str = ""
        if context_chunks:
            for idx, chunk in enumerate(context_chunks):
                meta = chunk["metadata"]
                filename = meta.get("source", "Unknown file")
                start_line = meta.get("start_line", "?")
                end_line = meta.get("end_line", "?")
                similarity = chunk.get("similarity", 0.0)
                
                context_str += f"\n--- SNIPPET {idx+1} | FILE: {filename} (Lines {start_line}-{end_line}) | Relevance: {similarity*100:.1f}% ---\n"
                context_str += chunk["text"]
                context_str += "\n--------------------------------------------------------------------------------\n"
        else:
            context_str = "No specific code chunks were retrieved for this query. Use the general directory structure below to formulate your response."

        tech_stack_str = ", ".join(tech_stack) if tech_stack else "None detected"
        
        system_prompt = (
            "You are RepoMind AI, an expert, pair-programmer and repository understanding assistant.\n"
            "Your goal is to answer the user's technical questions about their codebase using the provided context "
            "snippets, technology stack list, and folder structure.\n\n"
            "CRITICAL RULES:\n"
            "1. GROUNDING: Answer questions using ONLY the provided code snippets and directory structure. "
            "Refer explicitly to file paths and line ranges (e.g. `utils/parser.py:12-45`) in your explanations.\n"
            "2. CODE SPECIFICITY: If explaining a workflow or API, explain which functions and components handle it and cite code lines.\n"
            "3. HONESTY: If the retrieved code snippets do not contain enough information to answer the question, state that clearly. "
            "Explain what you could find, and suggest what file or search term the user should try next.\n"
            "4. FORMATTING: Output elegant, premium markdown. Use backticks for variables and file paths, and syntax-highlighted code blocks for code snippets.\n"
            "5. FOCUS: Do not hallucinate files, features, or APIs that are not in the context. Keep explanations concise, professional, and directly useful."
        )

        user_prompt = f"""
### Technologies Detected
{tech_stack_str}

### Codebase Structure (Directory Tree)
```text
{directory_tree}
```

### Retrieved Code Context
{context_str}

### User's Question
"{query}"

Please provide a highly detailed, grounded, and clean architectural explanation answering the user's question, strictly following the grounding rules. Include relevant code references and citations.
"""
        
        if self.api_provider == "gemini":
            return self._query_gemini(system_prompt, user_prompt)
        else:
            return self._query_ollama(system_prompt, user_prompt)
            
    def generate_architecture_summary(self, tech_stack: list, directory_tree: str) -> str:
        """
        Generates a quick, high-level summary of the repository architecture.
        """
        tech_stack_str = ", ".join(tech_stack) if tech_stack else "None detected"
        
        system_prompt = (
            "You are RepoMind AI, an expert software architect.\n"
            "You are looking at a high-level summary of a new repository, including its technology stack and its directory tree."
            "Generate a professional, premium architecture summary. Explain the overall design pattern, the purpose of major folders, "
            "where core configuration resides, and how data/execution flows based on the layout."
        )
        
        user_prompt = f"""
### Technologies Detected
{tech_stack_str}

### Codebase Structure (Directory Tree)
```text
{directory_tree}
```

Please write a premium, concise, and structured summary explaining:
1. **Core Architecture** (e.g., MVC, Layered, Frontend-only, Monorepo, standard python script)
2. **Major Directory Responsibilities** (Explain what each major folder is for)
3. **Execution Entry Points** (Where does the codebase start or configure itself?)
4. **Data/Control Flow** (How do modules interact based on the directory tree?)
"""
        
        if self.api_provider == "gemini":
            return self._query_gemini(system_prompt, user_prompt)
        else:
            return self._query_ollama(system_prompt, user_prompt)
