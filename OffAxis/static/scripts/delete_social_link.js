import { get_csrf_token} from "./helpers/csrf.js";

document.addEventListener('DOMContentLoaded', function() {
    const linksContainer = document.getElementById("link-container");
    if (!linksContainer) return;

    linksContainer.addEventListener("click", async function(event) {
        const icon = event.target.closest(".delete-social-link");
        if (!icon) return;
        event.preventDefault();
        event.stopPropagation();

        const csrfToken = get_csrf_token();
        const li = icon.closest("li");
        const anchor = li ? li.querySelector("a") : null;
        const artistSlug =
            icon.getAttribute("data-artist-slug") ||
            linksContainer.getAttribute("data-artist-slug");

        const socialType =
            icon.getAttribute("data-social-type") ||
            (anchor && anchor.querySelector("button")
                ? anchor.querySelector("button").textContent.trim()
                : anchor ? anchor.textContent.trim() : "");
        const socialUrl =
            icon.getAttribute("data-social-url") ||
            (anchor ? anchor.getAttribute("href") : "");

        if (!artistSlug || !socialType || !socialUrl) {
            console.error("Missing social link data");
            return;
        }

        fetch("/delete_social_link_by_fields/", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded",
                "X-CSRFToken": csrfToken,
            },
            body: `artist_slug=${encodeURIComponent(artistSlug)}&type=${encodeURIComponent(socialType)}&url=${encodeURIComponent(socialUrl)}`,
        })
        .then(response => {
            if (response.ok) {
                const item = icon.closest("li");
                if (item) {
                    item.remove();
                } else {
                    icon.remove();
                }

                if (linksContainer.querySelectorAll(".link-item").length === 0) {
                    if (!document.getElementById("socials-helper")) {
                        const helper = document.createElement("li");
                        helper.className = "helper-text";
                        helper.id = "socials-helper";
                        helper.innerText = "Add a social link to help fans find you.";
                        linksContainer.appendChild(helper);
                    }
                }
            } else {
                console.error("Failed to delete social link");
            }
        })
        .catch(error => console.error("Error:", error));
    });
});
