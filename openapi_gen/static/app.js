document.addEventListener("DOMContentLoaded", () => {
    // Mode Selection
    const btnModeFile = document.getElementById("btn-mode-file");
    const btnModeRaw = document.getElementById("btn-mode-raw");
    const fileUploadMode = document.getElementById("file-upload-mode");
    const rawCodeMode = document.getElementById("raw-code-mode");
    const fileInput = document.getElementById("file-input");
    const selectedFileLabel = document.getElementById("selected-file-label");
    const rawCodeInput = document.getElementById("raw-code-input");
    const generateBtn = document.getElementById("generate-btn");
    const copyBtn = document.getElementById("copy-btn");

    // Output Elements
    const openapiPreview = document.getElementById("openapi-preview");
    const markdownPreview = document.getElementById("markdown-preview");
    const metricLatency = document.getElementById("metric-latency");
    const metricTokens = document.getElementById("metric-tokens");
    const metricValidation = document.getElementById("metric-validation");

    let currentMode = "file";
    let activeTab = "openapi";

    // Check Backend Health
    async function checkHealth() {
        try {
            const res = await fetch("/health");
            const data = await res.json();
            const statusContainer = document.getElementById("system-status");
            if (data.status === "healthy" && data.groq_configured) {
                statusContainer.innerHTML = `
          <span class="status-indicator ready"></span>
          <span class="status-text">Backend Ready (Groq Connected)</span>
        `;
            }
        } catch {
            const statusContainer = document.getElementById("system-status");
            statusContainer.innerHTML = `
        <span class="status-indicator"></span>
        <span class="status-text">Server Offline</span>
      `;
        }
    }
    checkHealth();

    // Mode Switchers
    btnModeFile.addEventListener("click", () => {
        currentMode = "file";
        btnModeFile.classList.add("active");
        btnModeRaw.classList.remove("active");
        fileUploadMode.style.display = "flex";
        rawCodeMode.style.display = "none";
    });

    btnModeRaw.addEventListener("click", () => {
        currentMode = "raw";
        btnModeRaw.classList.add("active");
        btnModeFile.classList.remove("active");
        rawCodeMode.style.display = "flex";
        fileUploadMode.style.display = "none";
    });

    // File Upload Handlers
    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            selectedFileLabel.textContent = `Selected: ${e.target.files[0].name}`;
            selectedFileLabel.style.display = "block";
        }
    });

    // Tab Navigation
    document.querySelectorAll(".tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");

            activeTab = btn.getAttribute("data-tab");
            document.querySelectorAll(".tab-content").forEach((c) => (c.style.display = "none"));
            document.getElementById(`tab-${activeTab}`).style.display = "block";
        });
    });

    // Copy Button
    copyBtn.addEventListener("click", () => {
        const textToCopy =
            activeTab === "openapi"
                ? openapiPreview.textContent
                : markdownPreview.textContent;
        navigator.clipboard.writeText(textToCopy);
        copyBtn.textContent = "Copied!";
        setTimeout(() => (copyBtn.textContent = "Copy Output"), 1800);
    });

    // Generate Handler
    generateBtn.addEventListener("click", async () => {
        generateBtn.disabled = true;
        generateBtn.textContent = "Extracting AST & Generating...";

        try {
            let response;
            if (currentMode === "file") {
                if (!fileInput.files.length) {
                    alert("Please select a .py file first.");
                    return;
                }
                const formData = new FormData();
                formData.append("file", fileInput.files[0]);

                response = await fetch("/api/v1/generate/file", {
                    method: "POST",
                    body: formData,
                });
            } else {
                const code = rawCodeInput.value.trim();
                if (!code) {
                    alert("Please write or paste FastAPI python code.");
                    return;
                }

                response = await fetch("/api/v1/generate/code", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ source_code: code, source_name: "snippet.py" }),
                });
            }

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || "Generation failed.");
            }

            const data = await response.json();

            // Render Outputs
            openapiPreview.textContent = JSON.stringify(data.openapi_spec, null, 2);
            markdownPreview.textContent = data.markdown_docs;

            // Update Telemetry tab
            metricLatency.textContent = `${data.latency_ms} ms`;
            metricTokens.textContent = data.total_tokens.toLocaleString();
            metricValidation.textContent = data.is_valid_schema ? "Passed (Valid)" : "Failed";
            metricValidation.style.color = data.is_valid_schema ? "#238636" : "#f85149";
        } catch (err) {
            alert(`Error: ${err.message}`);
        } finally {
            generateBtn.disabled = false;
            generateBtn.textContent = "Generate OpenAPI & Docs";
        }
    });
});