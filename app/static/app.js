const $ = id => document.getElementById(id);
let token = sessionStorage.getItem("token");

const api = (path, body) => fetch(path, {
  method: body ? "POST" : "GET",
  headers: { "Content-Type": "application/json", ...(token && { Authorization: "Bearer " + token }) },
  body: body && JSON.stringify(body)
});

function show() {
  $("auth").hidden = !!token;
  $("app").hidden = $("logout").hidden = !token;
  if (token) refreshCart();
}

async function enter(path) {
  const body = { email: $("email").value, password: $("password").value };
  if (path === "/api/signup") Object.assign(body, {
    diet: $("diet").value, city: $("city").value, address: $("address").value, budget: +$("budget").value,
    allergens: $("allergens").value.split(",").map(a => a.trim()).filter(Boolean)
  });
  const res = await api(path, body);
  const data = await res.json();
  if (!res.ok) return $("error").textContent = typeof data.detail === "string" ? data.detail : "Check the fields";
  sessionStorage.setItem("token", token = data.token);
  show();
}

function add(cls, text) {
  const el = document.createElement("div");
  el.className = cls;
  el.textContent = text;
  $("log").append(el);
  $("log").scrollTop = $("log").scrollHeight;
  return el;
}

async function refreshCart() {
  const res = await api("/api/cart");
  if (res.status === 401) return logout();
  const c = await res.json();
  $("cart").textContent = !res.ok ? c.detail : !c.items.length ? "Empty" :
    c.items.map(i => `${i.quantity} x ${i.name}  ₹${i.price * i.quantity}`).join("\n") + `\n\nTotal ₹${c.total}`;
}

async function send() {
  const message = $("msg").value.trim();
  if (!message || $("send").disabled) return;
  $("msg").value = "";
  $("send").disabled = true;
  add("me", message);
  let bubble = null, buffer = "";
  try {
    const res = await api("/api/genie/chat", { message });
    if (!res.ok) throw new Error();
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const parts = buffer.split("\n\n");
      buffer = parts.pop();
      for (const part of parts) {
        const e = JSON.parse(part.slice(6));
        if (e.type === "tool") {
          add("tool", `→ ${e.name} ${JSON.stringify(e.args || {})}`);
          bubble = null;
          refreshCart();
        } else if (e.type === "text") {
          bubble ||= add("bot", "");
          bubble.textContent += e.text;
        }
      }
    }
  } catch {
    add("bot", "Could not reach Genie. Please try again.");
  }
  $("send").disabled = false;
  refreshCart();
}

function logout() {
  sessionStorage.removeItem("token");
  token = null;
  $("log").textContent = "";
  show();
}

$("login").onclick = () => enter("/api/login");
$("signup").onclick = () => enter("/api/signup");
$("send").onclick = send;
$("msg").onkeydown = e => { if (e.key === "Enter") send(); };
$("logout").onclick = logout;
show();
