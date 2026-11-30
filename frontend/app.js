const API_URL = "https://chat-socket-app-2uek.onrender.com/messages";
const POLL_INTERVAL = 1500;

const usernameInput = document.getElementById("username");
const messageInput = document.getElementById("message-input");
const messageForm = document.getElementById("message-form");
const messageList = document.getElementById("message-list");
const connectionStatus = document.getElementById("connection-status");
const sendButton = document.getElementById("send-button");

function setStatus(message, state) {
  connectionStatus.textContent = message;
  connectionStatus.dataset.state = state;
}

function renderMessages(messages) {
  messageList.replaceChildren();

  if (messages.length === 0) {
    const emptyState = document.createElement("li");
    emptyState.className = "empty-state";
    emptyState.textContent = "No messages yet.";
    messageList.appendChild(emptyState);
    return;
  }

  for (const message of messages) {
    const item = document.createElement("li");
    item.className = "message";

    const name = document.createElement("span");
    name.className = "message-name";
    name.textContent = message.username;

    const text = document.createElement("p");
    text.className = "message-text";
    text.textContent = message.text;

    item.append(name, text);
    messageList.appendChild(item);
  }

  messageList.scrollTop = messageList.scrollHeight;
}

async function loadMessages() {
  try {
    const response = await fetch(API_URL);

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    const data = await response.json();
    renderMessages(data.messages);
    setStatus("Connected", "connected");
  } catch (error) {
    setStatus("Connection error. Check that the server is running.", "error");
  }
}

messageForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const username = usernameInput.value.trim();
  const text = messageInput.value.trim();

  if (!username || !text) {
    return;
  }

  sendButton.disabled = true;

  try {
    const response = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ username, text }),
    });

    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }

    messageInput.value = "";
    await loadMessages();
    messageInput.focus();
  } catch (error) {
    setStatus("Message could not be sent. Check the server.", "error");
  } finally {
    sendButton.disabled = false;
  }
});

loadMessages();
setInterval(loadMessages, POLL_INTERVAL);