import os
import gradio as gr
import shutil

# Import our modular utilities
from utils.repo_loader import RepoLoader
from utils.parser import CodeParser
from utils.embedder import LocalEmbedder
from utils.vector_store import VectorStoreManager
from utils.chatbot import ChatbotManager
from utils.readme_generator import ReadmeGenerator

# Global Singletons/Managers
repo_loader = RepoLoader()
code_parser = CodeParser()
embedder = LocalEmbedder()
vector_store = VectorStoreManager()

# Global states or default configurations can be loaded here

# Custom premium CSS
PREMIUM_CSS = """
body {
    background-color: #0b0f19 !important;
}
.gradio-container {
    font-family: 'Outfit', 'Inter', sans-serif !important;
    background: radial-gradient(circle at 90% 10%, rgba(139, 92, 246, 0.1) 0%, transparent 40%),
                radial-gradient(circle at 10% 90%, rgba(59, 130, 246, 0.1) 0%, transparent 40%) !important;
}
.header-container {
    text-align: center;
    padding: 2.5rem 1rem 1.5rem 1rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    margin-bottom: 2rem;
}
.header-title {
    font-size: 2.8rem !important;
    font-weight: 800 !important;
    background: linear-gradient(135deg, #a78bfa 0%, #60a5fa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
    letter-spacing: -0.05em;
}
.header-subtitle {
    color: #9ca3af !important;
    font-size: 1.1rem !important;
}
.glass-panel {
    background: rgba(17, 24, 39, 0.6) !important;
    backdrop-filter: blur(12px) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 16px !important;
    padding: 1.5rem !important;
    box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5) !important;
}
.status-box {
    padding: 1rem;
    border-radius: 12px;
    margin-bottom: 1rem;
    font-weight: 500;
}
.status-success {
    background: rgba(16, 185, 129, 0.1) !important;
    border: 1px solid rgba(16, 185, 129, 0.3) !important;
    color: #34d399 !important;
}
.status-error {
    background: rgba(239, 68, 68, 0.1) !important;
    border: 1px solid rgba(239, 68, 68, 0.3) !important;
    color: #f87171 !important;
}
.tech-badge {
    display: inline-block;
    background: linear-gradient(135deg, rgba(167, 139, 250, 0.15) 0%, rgba(96, 165, 250, 0.15) 100%);
    border: 1px solid rgba(167, 139, 250, 0.3);
    color: #c084fc;
    padding: 0.3rem 0.8rem;
    border-radius: 9999px;
    margin: 0.25rem;
    font-size: 0.85rem;
    font-weight: 600;
}
.stat-card {
    background: rgba(31, 41, 55, 0.4);
    border: 1px solid rgba(255, 255, 255, 0.05);
    border-radius: 12px;
    padding: 1rem;
    text-align: center;
}
.stat-value {
    font-size: 1.8rem;
    font-weight: 700;
    color: #f3f4f6;
}
.stat-label {
    font-size: 0.85rem;
    color: #9ca3af;
}
.snippet-card {
    background: rgba(17, 24, 39, 0.8) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 12px !important;
    margin-bottom: 1.5rem !important;
    overflow: hidden;
}
.snippet-header {
    background: rgba(31, 41, 55, 0.6) !important;
    padding: 0.6rem 1rem !important;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
    display: flex;
    justify-content: space-between;
    font-size: 0.9rem;
    font-weight: 600;
    color: #e5e7eb;
}
.snippet-body {
    padding: 1rem !important;
    font-family: 'Fira Code', 'Consolas', monospace !important;
    font-size: 0.85rem !important;
    color: #d1d5db !important;
    background: #0f172a !important;
    overflow-x: auto;
    white-space: pre;
}
"""

def make_tech_badges_html(tech_stack):
    if not tech_stack:
        return "<p style='color:#9ca3af;'>No frameworks/technologies auto-detected.</p>"
    
    html = "<div style='display: flex; flex-wrap: wrap; gap: 0.2rem;'>"
    for tech in tech_stack:
        html += f"<span class='tech-badge'>{tech}</span>"
    html += "</div>"
    return html

def get_chatbot_manager(api_provider, gemini_key, gemini_model, ollama_host, ollama_model):
    """Factory to build a ChatbotManager instance based on user preferences."""
    return ChatbotManager(
        api_provider=api_provider,
        gemini_key=gemini_key,
        gemini_model=gemini_model,
        ollama_host=ollama_host,
        ollama_model=ollama_model
    )

def handle_ingestion(ingest_type, github_url, zip_file, local_dir_path, 
                     api_provider, gemini_key, gemini_model, ollama_host, ollama_model, 
                     progress=gr.Progress()):
    """
    Orchestrates repository fetching, parsing, chunking, indexing, and architectural summary.
    """
    repo_path = ""
    repo_name = ""
    
    try:
        # Step 1: Loading
        progress(0.1, desc="Loading repository content...")
        if ingest_type == "GitHub URL":
            if not github_url.strip():
                raise ValueError("Please provide a valid GitHub repository URL.")
            repo_path = repo_loader.load_from_github(github_url, progress_callback=lambda msg: progress(0.2, desc=msg))
            # Get repo name from git folder
            repo_name = os.path.basename(repo_path)
        elif ingest_type == "ZIP File":
            if not zip_file:
                raise ValueError("Please upload a ZIP file.")
            repo_path = repo_loader.load_from_zip(zip_file.name, progress_callback=lambda msg: progress(0.2, desc=msg))
            repo_name = os.path.basename(repo_path)
        else:  # Local Directory
            if not local_dir_path.strip():
                raise ValueError("Please specify a local folder path.")
            repo_path = repo_loader.load_from_local_path(local_dir_path)
            repo_name = os.path.basename(repo_path)

        # Step 2: Parsing & Tech detection
        progress(0.4, desc="Scanning files and analyzing dependencies...")
        stats, indexable_files = code_parser.scan_repository(repo_path)
        tech_stack = code_parser.detect_dependencies(repo_path)
        directory_tree = code_parser.generate_directory_tree(repo_path, max_depth=3)

        if not indexable_files:
            raise ValueError("No supported source files found to index. Try a different repository.")

        # Step 3: Chunking
        progress(0.55, desc="Splitting code files into semantic chunks...")
        all_chunks = []
        for file in indexable_files:
            file_chunks = code_parser.chunk_file(file, repo_path)
            all_chunks.extend(file_chunks)

        # Step 4: Indexing in ChromaDB
        progress(0.7, desc="Indexing embeddings into vector store...")
        collection_name = vector_store.index_repository(
            repo_name=repo_name,
            chunks=all_chunks,
            embedder=embedder,
            progress_callback=lambda msg: progress(0.85, desc=msg)
        )

        # Step 5: Generating AI Architecture Summary (runs dynamically using user's active API config)
        progress(0.9, desc="Generating AI Architecture Summary...")
        cb_manager = get_chatbot_manager(api_provider, gemini_key, gemini_model, ollama_host, ollama_model)
        
        # Verify if API Key is configured before summary call
        if api_provider.lower() == "gemini" and not gemini_key.strip() and not os.environ.get("GEMINI_API_KEY"):
            architecture_summary = (
                "### Ingestion Succeeded!\n\n"
                "> [!WARNING]\n"
                "> **AI Summary Skipped**: Gemini API Key not provided. You can still use local semantic search, "
                "but to enable AI explanations and architecture summaries, please enter your Gemini API Key in the "
                "**Settings** tab and re-ingest."
            )
        else:
            try:
                architecture_summary = cb_manager.generate_architecture_summary(tech_stack, directory_tree)
            except Exception as sum_err:
                architecture_summary = f"*Could not generate summary automatically: {str(sum_err)}*"

        # Prepare outputs
        success_html = f"""
        <div class="status-box status-success">
            <h4>✓ Ingestion Completed Successfully!</h4>
            <p>Indexed <b>{len(all_chunks)}</b> code chunks across <b>{stats['total_files']}</b> scanned files. </p>
            <p><b>Storage Path:</b> {repo_path}</p>
        </div>
        """
        
        tech_html = make_tech_badges_html(tech_stack)
        
        total_size_mb = f"{stats['total_size_bytes'] / (1024 * 1024):.2f} MB"
        
        # We also want to return a list of files for visual reference
        files_dropdown_choices = [os.path.relpath(f, repo_path).replace("\\", "/") for f in indexable_files]
        
        progress(1.0, desc="Done!")
        
        return (
            success_html,
            tech_html,
            str(stats['total_files']),
            total_size_mb,
            str(len(all_chunks)),
            f"```text\n{directory_tree}\n```",
            architecture_summary,
            repo_name,             # State updates
            tech_stack,            # State updates
            directory_tree,        # State updates
            repo_path,             # State updates
            gr.update(choices=files_dropdown_choices, value=files_dropdown_choices[0] if files_dropdown_choices else None)
        )

    except Exception as e:
        error_html = f"""
        <div class="status-box status-error">
            <h4>✗ Ingestion Failed</h4>
            <p>{str(e)}</p>
        </div>
        """
        return (
            error_html,
            "<p style='color:#f87171;'>No technologies detected.</p>",
            "0", "0.00 MB", "0", "```text\n(None)\n```",
            f"### Ingestion Error\n\n{str(e)}",
            "", [], "", "",
            gr.update(choices=[], value=None)
        )

def handle_chat(message, history, repo_name_state, tech_stack_state, directory_tree_state,
                api_provider, gemini_key, gemini_model, ollama_host, ollama_model):
    """
    Performs standard RAG chatbot logic on user query.
    """
    if history is None:
        history = []
        
    # Append the user's message to history
    history.append({"role": "user", "content": message})

    if not repo_name_state:
        history.append({"role": "assistant", "content": "Please ingest a repository first in the **Repository Ingestion** tab!"})
        return "", history

    try:
        # Step 1: Search relevant context
        results = vector_store.similarity_search(
            collection_name=repo_name_state,
            query=message,
            embedder=embedder,
            n_results=5
        )
        
        # Step 2: Initialize Chatbot Manager and get response
        cb_manager = get_chatbot_manager(api_provider, gemini_key, gemini_model, ollama_host, ollama_model)
        
        response = cb_manager.generate_response(
            query=message,
            context_chunks=results,
            tech_stack=tech_stack_state,
            directory_tree=directory_tree_state
        )
        
        history.append({"role": "assistant", "content": response})
        return "", history
    except Exception as e:
        history.append({"role": "assistant", "content": f"An error occurred while answering your question: {str(e)}"})
        return "", history

def handle_semantic_search(query, repo_name_state):
    """
    Performs similarity search and outputs matching raw code chunks cleanly.
    """
    if not repo_name_state:
        return "Please ingest a repository first in the **Repository Ingestion** tab."
        
    if not query.strip():
        return "Please type a semantic query (e.g. 'Where is authentication managed?')."

    try:
        results = vector_store.similarity_search(
            collection_name=repo_name_state,
            query=query,
            embedder=embedder,
            n_results=5
        )
        
        if not results:
            return "No matching code segments found in the vector database."
            
        html = ""
        for idx, item in enumerate(results):
            meta = item["metadata"]
            file = meta.get("source", "Unknown file")
            start = meta.get("start_line", 1)
            end = meta.get("end_line", 1)
            sim = item.get("similarity", 0.0)
            text = item["text"]
            
            # Simple escape for HTML safety inside code snippets
            safe_text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            
            html += f"""
            <div class="snippet-card">
                <div class="snippet-header">
                    <span>📄 {file} (Lines {start}-{end})</span>
                    <span style="color: #38bdf8; font-weight: 700;">Relevance: {sim*100:.1f}%</span>
                </div>
                <pre class="snippet-body"><code>{safe_text}</code></pre>
            </div>
            """
        return html
    except Exception as e:
        return f"<p style='color:#f87171;'>Search error: {str(e)}</p>"

def handle_readme_generation(repo_name_state, tech_stack_state, directory_tree_state, additional_notes,
                             api_provider, gemini_key, gemini_model, ollama_host, ollama_model, 
                             progress=gr.Progress()):
    """
    Uses the ReadmeGenerator to compose high-quality documentation.
    """
    if not repo_name_state:
        return "Please ingest a repository first in the **Repository Ingestion** tab."
        
    progress(0.2, desc="Preparing repository context...")
    cb_manager = get_chatbot_manager(api_provider, gemini_key, gemini_model, ollama_host, ollama_model)
    generator = ReadmeGenerator(cb_manager)
    
    progress(0.5, desc="Generating README using AI model...")
    try:
        readme_md = generator.generate_readme(
            repo_name=repo_name_state,
            tech_stack=tech_stack_state,
            directory_tree=directory_tree_state,
            additional_instructions=additional_notes
        )
        progress(1.0, desc="Completed README!")
        return readme_md
    except Exception as e:
        return f"Error generating README: {str(e)}"

def handle_readme_save(readme_content, repo_path_state):
    """
    Saves generated README.md directly to the ingested repo's root folder.
    """
    if not repo_path_state or not os.path.exists(repo_path_state):
        return gr.update(value="✗ Error: Repository path not found or deleted.", visible=True)
        
    if not readme_content or readme_content.startswith("Please ingest") or readme_content.startswith("Error generating"):
        return gr.update(value="✗ Error: Valid README content is missing.", visible=True)
        
    try:
        dest = os.path.join(repo_path_state, "README_REPOMIND.md")
        with open(dest, "w", encoding="utf-8") as f:
            f.write(readme_content)
        return gr.update(value=f"✓ Successfully saved README as `README_REPOMIND.md` inside: \n{repo_path_state}", visible=True)
    except Exception as e:
        return gr.update(value=f"✗ Failed to save README: {str(e)}", visible=True)

# Build beautiful Gradio Blocks Interface
with gr.Blocks(css=PREMIUM_CSS, title="RepoMind AI — Codebase Assistant") as demo:
    
    # Stateful variables to hold current ingested codebase data
    repo_name_state = gr.State("")
    tech_stack_state = gr.State([])
    directory_tree_state = gr.State("")
    repo_path_state = gr.State("")
    
    # Title Banner
    with gr.Group(elem_classes="header-container"):
        gr.Markdown("# RepoMind AI", elem_classes="header-title")
        gr.Markdown("AI-Powered GitHub Repository Explainer & Codebase Assistant", elem_classes="header-subtitle")
        
    # Main Tabs
    with gr.Tabs():
        
        # Tab 1: Repository Ingestion
        with gr.TabItem("⚙ Ingest Repository"):
            with gr.Row():
                with gr.Column(scale=5, elem_classes="glass-panel"):
                    gr.Markdown("### Ingest Your Project")
                    
                    ingest_type = gr.Radio(
                        choices=["GitHub URL", "ZIP File", "Local Directory"],
                        value="GitHub URL",
                        label="Ingestion Source"
                    )
                    
                    # Ingestion input groups
                    with gr.Group():
                        git_url_input = gr.Textbox(
                            placeholder="https://github.com/username/repository.git",
                            label="GitHub Repository URL",
                            visible=True
                        )
                        zip_file_input = gr.File(
                            label="Upload Project ZIP",
                            file_types=[".zip"],
                            visible=False
                        )
                        local_path_input = gr.Textbox(
                            placeholder="d:\\RepoMind_AI\\my_project",
                            label="Local Folder Absolute Path",
                            visible=False
                        )
                        
                    # Handle Ingestion Inputs Visibility Toggling
                    def toggle_inputs(choice):
                        return (
                            gr.update(visible=(choice == "GitHub URL")),
                            gr.update(visible=(choice == "ZIP File")),
                            gr.update(visible=(choice == "Local Directory"))
                        )
                    ingest_type.change(toggle_inputs, inputs=[ingest_type], outputs=[git_url_input, zip_file_input, local_path_input])
                    
                    ingest_btn = gr.Button("🚀 Index and Analyze Codebase", variant="primary")
                    status_output = gr.HTML("<div style='color: #9ca3af;'>Ready to ingest. Provide a codebase and click Index.</div>")
                    
                with gr.Column(scale=5, elem_classes="glass-panel"):
                    gr.Markdown("### Repository Overview")
                    
                    with gr.Row():
                        with gr.Column(scale=1):
                            with gr.Group(elem_classes="stat-card"):
                                files_stat = gr.Markdown("0", elem_classes="stat-value")
                                gr.Markdown("Scanned Files", elem_classes="stat-label")
                        with gr.Column(scale=1):
                            with gr.Group(elem_classes="stat-card"):
                                size_stat = gr.Markdown("0.00 MB", elem_classes="stat-value")
                                gr.Markdown("Code Size", elem_classes="stat-label")
                        with gr.Column(scale=1):
                            with gr.Group(elem_classes="stat-card"):
                                chunks_stat = gr.Markdown("0", elem_classes="stat-value")
                                gr.Markdown("Vector Chunks", elem_classes="stat-label")
                                
                    gr.Markdown("#### Auto-Detected Technologies")
                    tech_output = gr.HTML("<p style='color:#9ca3af;'>No technologies detected yet.</p>")
                    
                    files_selector = gr.Dropdown(choices=[], label="Scanned Files List", interactive=True)
            
            with gr.Row():
                with gr.Column(scale=4, elem_classes="glass-panel"):
                    gr.Markdown("### Folder Structure Intelligence")
                    folder_tree_output = gr.Markdown("```text\n(None)\n```")
                    
                with gr.Column(scale=6, elem_classes="glass-panel"):
                    gr.Markdown("### AI Architecture Summary")
                    architecture_summary_output = gr.Markdown("The architectural analysis will be printed here once codebase indexing is complete.")

        # Tab 2: AI Q&A Chatbot
        with gr.TabItem("💬 AI Codebase Chat"):
            with gr.Row():
                with gr.Column(scale=7, elem_classes="glass-panel"):
                    gr.Markdown("### Chat with your Codebase")
                    chatbot = gr.Chatbot(label="RepoMind AI Assistant", height=500)
                    
                    with gr.Row():
                        chat_msg = gr.Textbox(
                            placeholder="e.g., 'Explain the entry point file structure', 'Where is JWT token generation?'",
                            label="Type your technical question...",
                            scale=9
                        )
                        send_btn = gr.Button("⚡ Ask", scale=1, variant="primary")
                        
                    # Handle chat actions
                    gr.on(
                        triggers=[chat_msg.submit, send_btn.click],
                        fn=handle_chat,
                        inputs=[chat_msg, chatbot, repo_name_state, tech_stack_state, directory_tree_state,
                                # Settings inputs:
                                gr.State("gemini"),  # Handled dynamically below by linking settings values
                                gr.State(""), 
                                gr.State(""), 
                                gr.State(""), 
                                gr.State("")
                               ],
                        outputs=[chat_msg, chatbot]
                    )
                
                with gr.Column(scale=3, elem_classes="glass-panel"):
                    gr.Markdown("### RAG Information Panel")
                    gr.Markdown(
                        "Ask technical questions regarding your codebase. The chatbot performs "
                        "**Semantic Vector Retrieval** to find the 5 most relevant code chunks, "
                        "injects them along with the directory structure into a premium system prompt, "
                        "and generates highly accurate, grounded architecture answers."
                    )
                    gr.Markdown("---")
                    gr.Markdown(
                        "**Example Questions to Ask:**\n"
                        "- *'Explain project architecture'* \n"
                        "- *'Where is database schema setup?'*\n"
                        "- *'Explain the authentication flow'* \n"
                        "- *'Trace the backend service layers'*"
                    )

        # Tab 3: Semantic Code Search
        with gr.TabItem("🔍 Semantic Search"):
            with gr.Row():
                with gr.Column(scale=10, elem_classes="glass-panel"):
                    gr.Markdown("### Semantic Similarity Code Search")
                    gr.Markdown("Search for code concepts semantically (based on meaning) rather than simple text string matches.")
                    
                    with gr.Row():
                        search_query = gr.Textbox(
                            placeholder="e.g. 'Express error handling middleware' or 'JSON web token verify'",
                            label="Enter semantic concept..."
                        )
                        search_btn = gr.Button("Search Code", variant="primary")
                        
                    search_results_output = gr.HTML("<p style='color:#9ca3af;'>Search results will be displayed here as formatted code snippet cards.</p>")
                    
                    search_btn.click(
                        handle_semantic_search,
                        inputs=[search_query, repo_name_state],
                        outputs=[search_results_output]
                    )

        # Tab 4: README Generator
        with gr.TabItem("📝 README Generator"):
            with gr.Row():
                with gr.Column(scale=4, elem_classes="glass-panel"):
                    gr.Markdown("### Automatic README Generator")
                    gr.Markdown(
                        "Generates standard-compliant, extremely professional `README.md` documents "
                        "for your repo based on the directory layout, detected frameworks, and custom guidelines."
                    )
                    
                    additional_notes = gr.Textbox(
                        placeholder="e.g., 'Include setup instructions for Windows users', 'Targeting beginners, explain Redux details'",
                        label="Custom Instructions / Guidelines (Optional)",
                        lines=5
                    )
                    
                    readme_btn = gr.Button("✨ Auto-Generate README.md", variant="primary")
                    
                    save_readme_btn = gr.Button("💾 Save README.md to Codebase Root", variant="secondary")
                    save_status = gr.Markdown(visible=False)
                    
                with gr.Column(scale=6, elem_classes="glass-panel"):
                    gr.Markdown("### Generated Markdown Output")
                    readme_md_output = gr.Markdown("Documentation will be shown here. You can copy the generated code directly.")
                    
                    # Generate and save event bindings
                    readme_btn.click(
                        handle_readme_generation,
                        inputs=[
                            repo_name_state, tech_stack_state, directory_tree_state, additional_notes,
                            gr.State("gemini"), gr.State(""), gr.State(""), gr.State(""), gr.State("") # Dynamically updated
                        ],
                        outputs=[readme_md_output]
                    )
                    
                    save_readme_btn.click(
                        handle_readme_save,
                        inputs=[readme_md_output, repo_path_state],
                        outputs=[save_status]
                    )

        # Tab 5: Settings
        with gr.TabItem("⚙ Settings"):
            with gr.Column(elem_classes="glass-panel"):
                gr.Markdown("### AI Provider & LLM Engine Settings")
                gr.Markdown(
                    "Configure your preferred AI model. Gemini 1.5 Flash provides fast, grounded explanations "
                    "with high context, while Ollama lets you run fully local open-source models (e.g. Llama3)."
                )
                
                # Determine default provider dynamically based on environment keys
                has_gemini_key = bool(os.environ.get("GEMINI_API_KEY", ""))
                default_provider = "Gemini" if has_gemini_key else "Ollama"
                
                settings_api_provider = gr.Dropdown(
                    choices=["Gemini", "Ollama"],
                    value=default_provider,
                    label="AI API Provider"
                )
                
                # Gemini subgroup
                with gr.Group(visible=(default_provider == "Gemini")) as gemini_group:
                    settings_gemini_key = gr.Textbox(
                        label="Google Gemini API Key",
                        placeholder="AIzaSy...",
                        type="password",
                        value=os.environ.get("GEMINI_API_KEY", "")
                    )
                    settings_gemini_model = gr.Dropdown(
                        choices=["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash-exp"],
                        value="gemini-1.5-flash",
                        label="Gemini Model Name",
                        allow_custom_value=True
                    )
                    
                # Ollama subgroup
                with gr.Group(visible=(default_provider == "Ollama")) as ollama_group:
                    settings_ollama_host = gr.Textbox(
                        label="Ollama API Host URL",
                        value="http://localhost:11434"
                    )
                    settings_ollama_model = gr.Textbox(
                        label="Ollama Model Name",
                        value="llama3",
                        placeholder="e.g. llama3, codellama, mistral"
                    )
                    
                # Toggle Settings Groups
                def toggle_settings(provider):
                    return (
                        gr.update(visible=(provider == "Gemini")),
                        gr.update(visible=(provider == "Ollama"))
                    )
                settings_api_provider.change(
                    toggle_settings, 
                    inputs=[settings_api_provider], 
                    outputs=[gemini_group, ollama_group]
                )
                
                # We need a hidden way to pass active settings to chatbot / readme generations
                # Let's bind changes from UI to hidden state / directly to event listeners.
                # In Gradio, we can link inputs directly, but we want all buttons in other tabs to consume these settings.
                # Let's bind them explicitly by updating the event registrations in python!
                # To do this cleanly, we can register the triggers on the Ingest, Chat, and Readme buttons using the settings inputs.

    # ------------------ EVENT REGISTERINGS AND BINDINGS ------------------
    # Trigger Ingestion:
    ingest_btn.click(
        fn=handle_ingestion,
        inputs=[
            ingest_type, git_url_input, zip_file_input, local_path_input,
            settings_api_provider, settings_gemini_key, settings_gemini_model, settings_ollama_host, settings_ollama_model
        ],
        outputs=[
            status_output, tech_output, files_stat, size_stat, chunks_stat, 
            folder_tree_output, architecture_summary_output, 
            repo_name_state, tech_stack_state, directory_tree_state, repo_path_state,
            files_selector
        ]
    )

    # Re-register Chat with settings:
    # Instead of gr.State, we pass the actual input elements from the Settings tab!
    # This is incredibly powerful and ensures the settings inputs are always in-sync when buttons are clicked!
    send_btn.click(
        fn=handle_chat,
        inputs=[
            chat_msg, chatbot, repo_name_state, tech_stack_state, directory_tree_state,
            settings_api_provider, settings_gemini_key, settings_gemini_model, settings_ollama_host, settings_ollama_model
        ],
        outputs=[chat_msg, chatbot]
    )
    chat_msg.submit(
        fn=handle_chat,
        inputs=[
            chat_msg, chatbot, repo_name_state, tech_stack_state, directory_tree_state,
            settings_api_provider, settings_gemini_key, settings_gemini_model, settings_ollama_host, settings_ollama_model
        ],
        outputs=[chat_msg, chatbot]
    )
    
    # Re-register README button with active settings:
    readme_btn.click(
        fn=handle_readme_generation,
        inputs=[
            repo_name_state, tech_stack_state, directory_tree_state, additional_notes,
            settings_api_provider, settings_gemini_key, settings_gemini_model, settings_ollama_host, settings_ollama_model
        ],
        outputs=[readme_md_output]
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860, share=False)
