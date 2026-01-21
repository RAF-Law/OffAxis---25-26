function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let i = 0; i < cookies.length; i++) {
            const c = cookies[i].trim();
            if (c.startsWith(name + "=")) {
                cookieValue = decodeURIComponent(c.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

document.addEventListener("DOMContentLoaded", () => {
    const pending = {}; // slug -> boolean

    // find container to place Save button (fallback to body)
    const actionsContainer =
        document.getElementById("awaiting-approval-actions") || document.body;

    const saveButton = document.createElement("button");
    saveButton.id = "save-artist-approvals";
    saveButton.textContent = "Save changes";
    saveButton.className = "btn btn-primary mt-3";
    saveButton.style.display = "none";
    actionsContainer.appendChild(saveButton);

    function setSaveVisibility() {
        saveButton.style.display = Object.keys(pending).length ? "inline-block" : "none";
    }

    document.querySelectorAll(".artist-approve-tickbox").forEach((cb) => {
        // store initial state
        cb.dataset.initial = cb.checked ? "true" : "false";

        cb.addEventListener("change", () => {
            const slug = cb.dataset.slug;
            const approve = cb.checked;
            const initial = cb.dataset.initial === "true";
            if (approve === initial) {
                delete pending[slug];
            } else {
                pending[slug] = approve;
            }
            setSaveVisibility();
        });
    });

    saveButton.addEventListener("click", async () => {
        const slugs = Object.keys(pending);
        if (!slugs.length) return;

        saveButton.disabled = true;
        const csrftoken = getCookie("csrftoken");
        const approvals = Object.entries(pending).map(([slug, approve]) => ({ slug, approve }));

        try {
            const res = await fetch("/api/toggle-artist-approvals-batch/", {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "X-CSRFToken": csrftoken,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ approvals }),
            });
            if (!res.ok) {
                const txt = await res.text();
                throw new Error(txt || `HTTP ${res.status}`);
            }
            const data = await res.json();
            if (data.success) {
                window.location.reload();
            } else {
                alert(data.error || "Failed to save changes");
                saveButton.disabled = false;
            }
        } catch (err) {
            console.error("Batch approval save error:", err);
            alert("Network error saving approvals");
            saveButton.disabled = false;
        }
    });
});
