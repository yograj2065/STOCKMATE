const KEY = "stockmate_token";
export const getToken = () => sessionStorage.getItem(KEY);
export const setToken = (token) =>
  token ? sessionStorage.setItem(KEY, token) : sessionStorage.removeItem(KEY);

function message(value) {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(message).join(" ");
  if (value && typeof value === "object")
    return Object.entries(value)
      .map(([k, v]) => `${k}: ${message(v)}`)
      .join(" · ");
  return "Request failed.";
}

export async function api(path, options = {}) {
  const token = getToken();
  const response = await fetch(`/api/${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Token ${token}` } : {}),
      ...options.headers,
    },
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && token && !["login/", "register/"].includes(path)) {
    setToken(null);
    window.dispatchEvent(new Event("stockmate-session-expired"));
  }
  if (!response.ok) throw new Error(message(data.detail || data));
  return data;
}

export async function downloadFile(path, filename) {
  const response = await fetch(`/api/${path}`, {
    headers: { Authorization: `Token ${getToken()}` },
  });
  if (!response.ok)
    throw new Error("Unable to download the file. Sign in again if your session expired.");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
