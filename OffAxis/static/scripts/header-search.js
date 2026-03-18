document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("headerSearchToggle");
  const box = document.getElementById("headerSearchBox");
  const input = document.getElementById("headerSearchInput");
  const list = document.getElementById("headerSearchSuggestions");

  if (!toggle || !box || !input || !list) return;

  let controller = null;

  const render = (items) => {
    list.innerHTML = "";
    items.forEach((item) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = `/artist/${item.slug}/`;
      a.textContent = item.name;
      li.appendChild(a);
      list.appendChild(li);
    });
  };

  const fetchSuggestions = async (q) => {
    if (controller) controller.abort();
    controller = new AbortController();

    const res = await fetch(`/api/search-artists/?q=${encodeURIComponent(q)}`, {
      signal: controller.signal,
      headers: { "X-Requested-With": "XMLHttpRequest" },
    });

    if (!res.ok) return [];
    const data = await res.json();
    return data.results || [];
  };

  toggle.addEventListener("click", () => {
    box.classList.toggle("hidden");
    if (!box.classList.contains("hidden")) input.focus();
  });

  input.addEventListener("input", async (e) => {
    const q = e.target.value.trim();
    if (!q) {
      render([]);
      return;
    }

    try {
      const items = await fetchSuggestions(q);
      render(items);
    } catch (err) {
      if (err.name !== "AbortError") console.error(err);
    }
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".header-search")) {
      box.classList.add("hidden");
    }
  });
});
