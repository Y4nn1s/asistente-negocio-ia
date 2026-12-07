(() => {
    const CHAT_ENDPOINT = "/api/chat/";
    const REQUEST_TIMEOUT_MS = 25000;
    const MAX_MESSAGE_LENGTH = 500;

    const chatForm = document.getElementById("chat-form");
    const messageInput = document.getElementById("message-input");
    const sendBtn = document.getElementById("send-btn");
    const chatMessages = document.getElementById("chat-messages");
    const loadingIndicator = document.getElementById("loading-indicator");
    const charCounter = document.getElementById("char-counter");
    const chipButtons = Array.from(document.querySelectorAll(".chip-btn"));

    let isRequestInFlight = false;

    function getCookie(name) {
        if (!document.cookie) {
            return "";
        }
        const prefix = `${name}=`;
        const cookies = document.cookie.split(";");
        for (const rawCookie of cookies) {
            const cookie = rawCookie.trim();
            if (cookie.startsWith(prefix)) {
                return decodeURIComponent(cookie.slice(prefix.length));
            }
        }
        return "";
    }

    function getCsrfToken() {
        const cookieToken = getCookie("csrftoken");
        if (cookieToken) {
            return cookieToken;
        }
        const metaTag = document.querySelector('meta[name="csrf-token"]');
        return metaTag ? metaTag.getAttribute("content") || "" : "";
    }

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function updateCharCounter() {
        if (!charCounter) {
            return;
        }
        const length = messageInput.value.length;
        charCounter.textContent = `${length}/${MAX_MESSAGE_LENGTH}`;
    }

    function setLoadingState(loading) {
        isRequestInFlight = loading;
        messageInput.disabled = loading;
        sendBtn.disabled = loading;
        for (const chip of chipButtons) {
            chip.disabled = loading;
        }
        loadingIndicator.hidden = !loading;
        if (loading) {
            scrollToBottom();
        } else {
            messageInput.focus();
        }
    }

    function appendFormattedLine(container, lineText) {
        const boldPattern = /\*\*([^*]+)\*\*/g;
        let lastIndex = 0;
        let match;

        while ((match = boldPattern.exec(lineText)) !== null) {
            if (match.index > lastIndex) {
                container.appendChild(
                    document.createTextNode(lineText.slice(lastIndex, match.index))
                );
            }
            const strong = document.createElement("strong");
            strong.textContent = match[1];
            container.appendChild(strong);
            lastIndex = boldPattern.lastIndex;
        }

        if (lastIndex < lineText.length) {
            container.appendChild(document.createTextNode(lineText.slice(lastIndex)));
        }
    }

    function createBubbleContent(text) {
        const fragment = document.createDocumentFragment();
        const lines = String(text).split(/\r?\n/);

        lines.forEach((line, index) => {
            appendFormattedLine(fragment, line);
            if (index < lines.length - 1) {
                fragment.appendChild(document.createElement("br"));
            }
        });

        return fragment;
    }

    function appendMessage(role, text) {
        const article = document.createElement("article");
        article.className = `message message-${role}`;

        const meta = document.createElement("div");
        meta.className = "message-meta";
        if (role === "user") {
            meta.textContent = "Tú";
        } else if (role === "error") {
            meta.textContent = "Aviso";
        } else {
            meta.textContent = "Asistente NovaTech";
        }

        const bubble = document.createElement("div");
        bubble.className = "message-bubble";
        bubble.appendChild(createBubbleContent(text));

        article.appendChild(meta);
        article.appendChild(bubble);
        chatMessages.appendChild(article);
        scrollToBottom();
    }

    async function sendMessage(rawText) {
        if (isRequestInFlight) {
            return;
        }

        const message = rawText.trim();
        if (!message) {
            return;
        }

        if (message.length > MAX_MESSAGE_LENGTH) {
            appendMessage(
                "error",
                `Tu consulta supera el máximo permitido de ${MAX_MESSAGE_LENGTH} caracteres.`
            );
            return;
        }

        appendMessage("user", message);
        messageInput.value = "";
        updateCharCounter();
        setLoadingState(true);

        const controller = new AbortController();
        const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

        try {
            const response = await fetch(CHAT_ENDPOINT, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCsrfToken(),
                },
                body: JSON.stringify({ message }),
                signal: controller.signal,
            });

            let data = null;
            try {
                data = await response.json();
            } catch {
                data = null;
            }

            if (!response.ok) {
                const backendError =
                    data && typeof data.error === "string" && data.error.trim()
                        ? data.error.trim()
                        : "Ocurrió un error al consultar al asistente. Intenta nuevamente.";
                appendMessage("error", backendError);
                return;
            }

            if (data && typeof data.reply === "string" && data.reply.trim()) {
                appendMessage("assistant", data.reply.trim());
            } else {
                appendMessage(
                    "error",
                    "El servidor no devolvió una respuesta válida. Intenta de nuevo."
                );
            }
        } catch (error) {
            if (error && error.name === "AbortError") {
                appendMessage(
                    "error",
                    "La solicitud superó el tiempo máximo de espera (25 segundos). Intenta de nuevo."
                );
            } else if (error instanceof TypeError) {
                appendMessage(
                    "error",
                    "No se pudo conectar con el servidor. Verifica tu conexión a internet e intenta nuevamente."
                );
            } else {
                appendMessage(
                    "error",
                    "Ocurrió un error inesperado al procesar tu consulta."
                );
            }
        } finally {
            window.clearTimeout(timeoutId);
            setLoadingState(false);
        }
    }

    chatForm.addEventListener("submit", (event) => {
        event.preventDefault();
        sendMessage(messageInput.value);
    });

    messageInput.addEventListener("input", updateCharCounter);

    for (const chip of chipButtons) {
        chip.addEventListener("click", () => {
            const question = chip.getAttribute("data-question") || chip.textContent || "";
            sendMessage(question);
        });
    }

    updateCharCounter();
})();
