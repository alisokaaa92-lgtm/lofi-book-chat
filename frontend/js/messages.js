const log = document.querySelector("#message-log");
const welcome = document.querySelector("#welcome").cloneNode(true);

let readingLatest = true;

log.addEventListener("scroll", () => {
    readingLatest = log.scrollHeight - log.clientHeight - log.scrollTop < 3;
});

window.addEventListener("resize", () => {
    if (readingLatest) scrollToLatest();
});

export function resetMessages() {
    log.replaceChildren(welcome.cloneNode(true));
}

export function scrollToLatest() {
    log.scrollTop = log.scrollHeight;
    readingLatest = true;
}

export function addMessage(message) {
    const item = document.createElement("article");
    const meta = document.createElement("span");
    const text = document.createElement("p");

    const own = message.sender === "user";
    item.className = own ? "message own-message" : "message bot-message";
    meta.textContent = own ? "Вы" : "Бот";
    meta.className = "message-meta";
    if (message.created_at) {
        const date = new Date(message.created_at);
        meta.textContent += " · " + date.toLocaleTimeString("ru-RU", {
            hour: "2-digit",
            minute: "2-digit"
        });
    }

    text.textContent = message.text;
    item.append(meta, text);
    log.append(item);
    scrollToLatest();
    return item;
}
