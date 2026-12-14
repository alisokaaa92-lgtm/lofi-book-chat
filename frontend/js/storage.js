const storageKey = "after-chapter-auth";

export function loadAccount() {
    try {
        const account = JSON.parse(localStorage.getItem(storageKey));
        if (typeof account?.token === "string" && account.token &&
            typeof account.username === "string" && account.username) {
            return account;
        }
    } catch {
        return null;
    }
    return null;
}

export function saveAccount(account) {
    try {
        if (account) {
            localStorage.setItem(storageKey, JSON.stringify(account));
        } else {
            localStorage.removeItem(storageKey);
        }
    } catch {
        return;
    }
}
