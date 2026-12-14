import { request, loadHistory } from "./api.js";
import { loadAccount, saveAccount } from "./storage.js";
import { addMessage, resetMessages, scrollToLatest } from "./messages.js";

const authForm = document.querySelector("#auth-form");
const username = document.querySelector("#username");
const password = document.querySelector("#password");
const authSwitch = document.querySelector("#auth-switch");
const authError = document.querySelector("#auth-error");
const messageForm = document.querySelector("#message-form");
const messageInput = document.querySelector("#message");
const chatError = document.querySelector("#chat-error");
const typing = document.querySelector("#typing");
const topics = document.querySelectorAll(".topic");

let account = null;
let registering = false;
let pendingQuestion = "";

function showError(element, text = "") {
    element.textContent = text;
    element.hidden = !text;
}

function setBusy(busy) {
    for (const element of document.querySelectorAll("button, input")) {
        element.disabled = busy;
    }
    if (!busy && account) messageInput.focus();
}

function showChat(visible) {
    document.querySelector("#main").classList.toggle("open", visible);
    document.querySelector("#auth-view").hidden = visible;
    document.querySelector("#chat-view").hidden = !visible;
    document.querySelector("#account-controls").hidden = !visible;
    document.querySelector("#account-label").textContent = visible ? account.username : "";
}

function setAuthMode(mode) {
    registering = mode;
    document.querySelector("#auth-title").textContent = mode ? "Создать аккаунт" : "Вход в чат";
    document.querySelector("#auth-intro").textContent = mode
        ? "Придумайте логин и пароль для чата поддержки."
        : "Войдите, чтобы написать боту и сохранять переписку.";
    document.querySelector("#auth-submit").textContent = mode ? "Зарегистрироваться" : "Войти";
    document.querySelector("#auth-switch-caption").textContent = mode ? "Уже есть аккаунт?" : "Впервые здесь?";
    authSwitch.textContent = mode ? "Войти" : "Создать аккаунт";
    password.autocomplete = mode ? "new-password" : "current-password";
    showError(authError);
}

authSwitch.addEventListener("click", () => {
    setAuthMode(!registering);
    password.value = "";
    username.focus();
});

function showLogin(message = "") {
    account = null;
    saveAccount(null);
    showChat(false);
    setAuthMode(false);
    resetMessages();
    showError(chatError);
    showError(authError, message);
    authForm.reset();
    messageForm.reset();
    username.focus();
}

async function openChat(user) {
    const history = await loadHistory(user);
    account = user;
    saveAccount(user);
    resetMessages();
    for (const message of history) addMessage(message);
    showChat(true);
    scrollToLatest();
    messageInput.value = pendingQuestion;
    pendingQuestion = "";
}

authForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showError(authError);
    const data = { username: username.value.trim(), password: password.value };
    if (!/^[a-zA-Z0-9_]{3,30}$/.test(data.username)) {
        showError(authError, "Логин должен содержать 3–30 латинских букв, цифр или знаков _.");
        username.focus();
        return;
    }
    const length = Array.from(data.password).length;
    if (length < 8 || length > 72 || !data.password.trim()) {
        showError(authError, "Пароль должен содержать 8–72 символа и хотя бы один непробельный.");
        password.focus();
        return;
    }

    setBusy(true);
    try {
        if (registering) {
            await request("/auth/register", "POST", data);
            setAuthMode(false);
        }
        const result = await request("/auth/login", "POST", data);
        await openChat({ token: result.access_token, username: result.username });
        authForm.reset();
    } catch (error) {
        showError(authError, error.message);
    } finally {
        setBusy(false);
    }
});

function handleChatError(error) {
    if (error.status === 401) {
        showLogin("Время входа истекло. Войдите снова, чтобы открыть чат.");
    } else {
        showError(chatError, error.message);
    }
}

async function send(text) {
    if (messageInput.disabled || !account) return;
    const question = text.trim();
    if (!question || Array.from(question).length > 500) {
        showError(chatError, "Введите сообщение длиной от 1 до 500 символов.");
        messageInput.focus();
        return;
    }

    showError(chatError);
    messageInput.value = "";
    setBusy(true);
    typing.hidden = false;
    const draft = addMessage({ sender: "user", text: question });
    const delay = new Promise(resolve => setTimeout(resolve, 750));

    try {
        const data = { session_id: account.sessionId, text: question };
        const result = await request("/chat/message", "POST", data, account.token);
        await delay;
        draft.remove();
        addMessage(result.message);
        addMessage(result.reply);
    } catch (error) {
        draft.remove();
        messageInput.value = question;
        handleChatError(error);
    } finally {
        typing.hidden = true;
        setBusy(false);
    }
}

messageForm.addEventListener("submit", event => {
    event.preventDefault();
    send(messageInput.value);
});

for (const topic of topics) {
    topic.addEventListener("click", () => {
        if (account) {
            send(topic.dataset.question);
        } else {
            pendingQuestion = topic.dataset.question;
            username.focus();
        }
    });
}

document.querySelector("#clear").addEventListener("click", async () => {
    if (!window.confirm("Очистить переписку с ботом?")) return;
    showError(chatError);
    setBusy(true);
    try {
        await request("/chat/history/" + account.sessionId, "DELETE", null, account.token);
        resetMessages();
        messageForm.reset();
    } catch (error) {
        handleChatError(error);
    } finally {
        setBusy(false);
    }
});

document.querySelector("#logout").addEventListener("click", () => showLogin());

async function restoreAccount() {
    const saved = loadAccount();
    if (!saved) return;
    setBusy(true);
    try {
        await openChat(saved);
    } catch (error) {
        if (error.status === 401) showLogin("Время входа истекло. Войдите снова.");
        else showError(authError, error.message);
    } finally {
        setBusy(false);
    }
}

restoreAccount();
