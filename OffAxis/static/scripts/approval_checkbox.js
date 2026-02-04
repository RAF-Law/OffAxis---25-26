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
    const pending = {};

    const actionsContainer =
        document.getElementById("awaiting-approval-actions") || document.body;

    const saveButton = document.createElement("button");
    saveButton.id = "save-artist-approvals";
    saveButton.textContent = "Save changes";
    saveButton.className = "btn btn-primary mt-3";
    saveButton.style.display = "none";
    actionsContainer.appendChild(saveButton);

    function setSaveVisibility() {
        saveButton.style.display = Object.keys(pending).length
            ? "inline-block"
            : "none";
    }

    const checkboxes = document.querySelectorAll(".artist-approve-tickbox");

    checkboxes.forEach((cb) => {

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

        const confirmed = window.confirm(
            "Are you sure you want to save these changes?"
        );

        if (!confirmed) {
            checkboxes.forEach((cb) => {
                const initial = cb.dataset.initial === "true";
                cb.checked = initial;
            });

            for (const key in pending) {
                delete pending[key];
            }

            setSaveVisibility();
            return;
        }

        saveButton.disabled = true;

        const csrftoken = getCookie("csrftoken");
        const approvals = Object.entries(pending).map(
            ([slug, approve]) => ({ slug, approve })
        );

        const isGigPage = !!document.querySelector(
            '.artist-approve-tickbox[data-type="gig"]'
        );
        const endpoint = isGigPage
            ? "/api/toggle-gig-approvals-batch/"
            : "/api/toggle-artist-approvals-batch/";

        try {
            const res = await fetch(endpoint, {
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

