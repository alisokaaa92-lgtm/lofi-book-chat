export async function request(path, method = "GET", data = null, token = "") {
    const headers = {};
    if (token) headers.Authorization = "Bearer " + token;
    if (data) headers["Content-Type"] = "application/json";

    let response;
    try {
        response = await fetch(path, {
            method,
            headers,
            body: data ? JSON.stringify(data) : null,
            signal: AbortSignal.timeout(10000)
        });
    } catch {
        throw new Error("Нет связи с сервером. Попробуйте ещё раз.");
    }

    if (response.status === 204) return;

    const result = await response.json().catch(() => null);
    if (!response.ok) {
        let message = "Ошибка сервера. Попробуйте ещё раз.";
        if (typeof result?.detail === "string") message = result.detail;
        if (response.status === 422) message = "Проверьте введённые данные.";
        const error = new Error(message);
        error.status = response.status;
        throw error;
    }
    return result;
}

export async function loadHistory(user) {
    if (user.sessionId) {
        try {
            return await request("/chat/history/" + user.sessionId, "GET", null, user.token);
        } catch (error) {
            if (error.status !== 404 && error.status !== 422) throw error;
        }
    }

    let session;
    try {
        session = await request("/chat/session", "GET", null, user.token);
    } catch (error) {
        if (error.status !== 404) throw error;
        session = await request("/chat/session", "POST", null, user.token);
    }
    user.sessionId = session.id;
    return request("/chat/history/" + session.id, "GET", null, user.token);
}
