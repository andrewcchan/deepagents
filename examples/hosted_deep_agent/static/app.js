/**
 * Deep Agent Server — Client Application
 * Communicates with LangGraph Agent Server REST & Streaming API.
 */

class AgentClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }

  async checkHealth() {
    try {
      const res = await fetch(`${this.baseUrl}/ok`);
      if (res.ok) return true;
    } catch {
      try {
        const res2 = await fetch(`${this.baseUrl}/healthz`);
        if (res2.ok) return true;
      } catch {
        return false;
      }
    }
    return false;
  }

  async createThread() {
    const res = await fetch(`${this.baseUrl}/threads`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
    if (!res.ok) {
      throw new Error(`Failed to create thread: ${res.statusText}`);
    }
    const data = await res.json();
    return data.thread_id;
  }

  async *streamRun(threadId, assistantId, userMessage) {
    const res = await fetch(`${this.baseUrl}/threads/${threadId}/runs/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        assistant_id: assistantId,
        input: {
          messages: [
            {
              role: "user",
              content: userMessage,
            },
          ],
        },
        stream_mode: ["messages", "values"],
      }),
    });

    if (!res.ok) {
      const errText = await res.text();
      throw new Error(`Server returned ${res.status}: ${errText}`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";

      for (const block of lines) {
        if (!block.trim()) continue;
        const blockLines = block.split("\n");
        let eventType = "message";
        let dataStr = "";

        for (const line of blockLines) {
          if (line.startsWith("event:")) {
            eventType = line.slice(6).trim();
          } else if (line.startsWith("data:")) {
            dataStr = line.slice(5).trim();
          }
        }

        if (dataStr) {
          try {
            const data = JSON.parse(dataStr);
            yield { event: eventType, data };
          } catch (e) {
            console.warn("Failed to parse SSE payload:", dataStr, e);
          }
        }
      }
    }
  }
}

// ── UI Controller ─────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  const defaultUrl = window.location.origin.includes("2024") || window.location.origin.includes("8000")
    ? window.location.origin
    : "http://127.0.0.1:2024";

  const elements = {
    serverUrlInput: document.getElementById("server-url-input"),
    serverStatusBadge: document.getElementById("server-status"),
    statusIndicator: document.getElementById("status-indicator"),
    statusLabel: document.getElementById("status-label"),
    threadIdText: document.getElementById("thread-id-text"),
    btnCopyThread: document.getElementById("btn-copy-thread"),
    btnNewChat: document.getElementById("btn-new-chat"),
    messagesContainer: document.getElementById("messages-container"),
    welcomeCard: document.getElementById("welcome-card"),
    chatForm: document.getElementById("chat-form"),
    userInput: document.getElementById("user-input"),
    btnSend: document.getElementById("btn-send"),
    presets: document.querySelectorAll(".preset-btn"),
  };

  let client = new AgentClient(defaultUrl);
  let currentThreadId = null;
  const assistantId = "agent";

  elements.serverUrlInput.value = defaultUrl;

  async function updateHealth() {
    const isOnline = await client.checkHealth();
    if (isOnline) {
      elements.serverStatusBadge.textContent = "Online";
      elements.serverStatusBadge.className = "badge connected";
      elements.statusIndicator.className = "indicator online";
      elements.statusLabel.textContent = "Server Online";
    } else {
      elements.serverStatusBadge.textContent = "Offline / Standby";
      elements.serverStatusBadge.className = "badge";
      elements.statusIndicator.className = "indicator busy";
      elements.statusLabel.textContent = "Connecting to Server...";
    }
  }

  async function initNewThread() {
    try {
      elements.statusLabel.textContent = "Creating Thread...";
      currentThreadId = await client.createThread();
      elements.threadIdText.textContent = currentThreadId;
      elements.messagesContainer.innerHTML = "";
      elements.messagesContainer.appendChild(elements.welcomeCard);
      elements.welcomeCard.style.display = "block";
      elements.statusLabel.textContent = "Ready";
    } catch (e) {
      console.warn("Could not create thread from server, generating client fallback:", e);
      currentThreadId = "thread_" + Math.random().toString(36).substring(2, 11);
      elements.threadIdText.textContent = currentThreadId;
    }
  }

  function appendMessage(role, content) {
    if (elements.welcomeCard) {
      elements.welcomeCard.style.display = "none";
    }

    const row = document.createElement("div");
    row.className = `message-row ${role}`;

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";

    if (role === "assistant" && window.marked) {
      bubble.innerHTML = marked.parse(content);
    } else {
      bubble.textContent = content;
    }

    row.appendChild(bubble);
    elements.messagesContainer.appendChild(row);
    elements.messagesContainer.scrollTop = elements.messagesContainer.scrollHeight;
    return bubble;
  }

  function appendToolCard(toolName, inputArgs) {
    const card = document.createElement("div");
    card.className = "tool-call-card";
    card.innerHTML = `
      <div class="tool-call-header">
        <span>🔧 Tool Call:</span> <strong>${toolName}</strong>
      </div>
      <div class="tool-call-body">
        <code>${JSON.stringify(inputArgs)}</code>
      </div>
    `;
    elements.messagesContainer.appendChild(card);
    elements.messagesContainer.scrollTop = elements.messagesContainer.scrollHeight;
    return card;
  }

  async function handleSend(text) {
    const query = text.trim();
    if (!query) return;

    if (!currentThreadId) {
      await initNewThread();
    }

    appendMessage("user", query);
    elements.userInput.value = "";
    elements.btnSend.disabled = true;
    elements.statusIndicator.className = "indicator busy";
    elements.statusLabel.textContent = "Agent Working...";

    let assistantBubble = null;
    let accumulatedContent = "";

    try {
      for await (const { event, data } of client.streamRun(currentThreadId, assistantId, query)) {
        if (event === "messages/partial" || event === "messages") {
          const chunk = Array.isArray(data) ? data[0] : data;
          if (chunk?.content) {
            if (!assistantBubble) {
              assistantBubble = appendMessage("assistant", "");
            }
            if (typeof chunk.content === "string") {
              accumulatedContent += chunk.content;
            } else if (Array.isArray(chunk.content)) {
              for (const part of chunk.content) {
                if (part.type === "text") accumulatedContent += part.text;
              }
            }
            assistantBubble.innerHTML = window.marked ? marked.parse(accumulatedContent) : accumulatedContent;
            elements.messagesContainer.scrollTop = elements.messagesContainer.scrollHeight;
          }

          if (chunk?.tool_calls && chunk.tool_calls.length > 0) {
            for (const tool of chunk.tool_calls) {
              appendToolCard(tool.name, tool.args);
            }
          }
        } else if (event === "values") {
          const messages = data?.messages || [];
          const lastMsg = messages[messages.length - 1];
          if (lastMsg && (lastMsg.role === "assistant" || lastMsg.type === "ai")) {
            if (!assistantBubble) {
              assistantBubble = appendMessage("assistant", "");
            }
            accumulatedContent = typeof lastMsg.content === "string" ? lastMsg.content : JSON.stringify(lastMsg.content);
            assistantBubble.innerHTML = window.marked ? marked.parse(accumulatedContent) : accumulatedContent;
          }
        }
      }

      if (!assistantBubble && !accumulatedContent) {
        appendMessage("assistant", "Completed run with no message content returned.");
      }
    } catch (err) {
      console.error("Run error:", err);
      appendMessage("assistant", `⚠️ Error communicating with Agent Server: ${err.message}\n\nPlease check that \`langgraph dev\` or the server is running at **${client.baseUrl}**.`);
    } finally {
      elements.btnSend.disabled = false;
      elements.statusIndicator.className = "indicator online";
      elements.statusLabel.textContent = "Ready";
      elements.messagesContainer.scrollTop = elements.messagesContainer.scrollHeight;
    }
  }

  // Event Listeners
  elements.serverUrlInput.addEventListener("change", () => {
    client = new AgentClient(elements.serverUrlInput.value);
    updateHealth();
  });

  elements.btnNewChat.addEventListener("click", () => {
    initNewThread();
  });

  elements.btnCopyThread.addEventListener("click", () => {
    if (currentThreadId) {
      navigator.clipboard.writeText(currentThreadId);
      elements.btnCopyThread.textContent = "✓";
      setTimeout(() => (elements.btnCopyThread.textContent = "📋"), 1500);
    }
  });

  elements.chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    handleSend(elements.userInput.value);
  });

  elements.userInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend(elements.userInput.value);
    }
  });

  elements.presets.forEach((btn) => {
    btn.addEventListener("click", () => {
      const prompt = btn.getAttribute("data-prompt");
      elements.userInput.value = prompt;
      handleSend(prompt);
    });
  });

  // Initialization
  updateHealth();
  initNewThread();
  setInterval(updateHealth, 10000);
});
