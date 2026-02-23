import { get_csrf_token } from "./helpers/csrf.js";

document.addEventListener("DOMContentLoaded", () => {
    const csrfToken = get_csrf_token();

    const addLinkButton = document.getElementById("add-social-link-button");
    const typeSelect = document.getElementById("social-type");
    const socialUrl = document.getElementById("social-url");
    const linksContainer = document.getElementById("link-container");

    if (linksContainer) {
        const hasLinks = linksContainer.querySelectorAll(".link-item").length > 0;
        if (hasLinks) {
            const helper = document.getElementById("socials-helper");
            if (helper) helper.remove();
        }
    }

    const urlPatterns = {
        "Facebook": /^https?:\/\/(www\.)?facebook\.com\/.+$/,
        "Twitter": /^https?:\/\/(www\.)?twitter\.com\/.+$/,
        "Instagram": /^https?:\/\/(www\.)?instagram\.com\/.+$/,
        "Youtube": /^https?:\/\/(www\.)?youtube\.com\/.+$/,
        "Spotify": /^https?:\/\/(www\.)?open\.spotify\.com\/.+$/,
        "Soundcloud": /^https?:\/\/(www\.)?soundcloud\.com\/.+$/,
    };

    if (addLinkButton) {
        addLinkButton.addEventListener("click", async () => {
            const selectedType = typeSelect.value;
            const url = socialUrl.value;
            const artistSlug = typeSelect.getAttribute("data-artist-slug");

            console.log('testing url pattern', urlPatterns[selectedType].test(url));

            if (!urlPatterns[selectedType].test(url)) {
                alert(`Invalid URL for ${selectedType}`);
                return;
            }

            const data = new FormData();
            data.append("type", selectedType);
            data.append("url", url);
            data.append("artist_slug", artistSlug);

            const existingLinks = linksContainer.querySelectorAll("li a");
            for (const link of existingLinks) {
                if (link.innerText.trim().toLowerCase() === selectedType.toLowerCase()) {
                    alert(`${selectedType} link already exists.`);
                    return;
                }
            }

            try {
                const res = await fetch("/add_social_link_on_artist/", {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": csrfToken,
                    },
                    body: data,
                });

                const json = await res.json();
                if (json.error) throw new Error(json.error);

                const newLinkLi = document.createElement("li");
                newLinkLi.className = "link-item";
                const newLinkA = document.createElement("a");
                newLinkA.href = url;

                const iconMap = {
                    Spotify: "/static/icons/spotify.png",
                    Instagram: "/static/icons/insta.png",
                    Facebook: "/static/icons/facebook.png",
                    YouTube: "/static/icons/youtube.png",
                    Youtube: "/static/icons/youtube.png",
                };

                const newImg = document.createElement("img");
                newImg.className = "social-logo";
                newImg.alt = selectedType;
                newImg.src = iconMap[selectedType] || "/static/icons/user.svg";
                newImg.style.width = "32px";
                newImg.style.height = "32px";
                newLinkA.appendChild(newImg);

                newLinkLi.appendChild(newLinkA);
                const attachDeleteIcon = (id) => {
                    const deleteDiv = document.createElement("div");
                    deleteDiv.className = "delete-social-link edit-only";
                    deleteDiv.setAttribute("data-social-link-id", id);
                    deleteDiv.setAttribute("data-social-type", selectedType);
                    deleteDiv.setAttribute("data-social-url", url);
                    if (artistSlug) {
                        deleteDiv.setAttribute("data-artist-slug", artistSlug);
                    }

                    const deleteImg = document.createElement("img");
                    deleteImg.src = "/static/icons/trash.svg";
                    deleteImg.alt = "Delete";
                    deleteImg.className = "delete-icon";

                    deleteDiv.appendChild(deleteImg);
                    newLinkLi.appendChild(deleteDiv);

                    const editControls = document.getElementById("edit-controls");
                    const toggle = document.getElementById("edit-profile-toggle");
                    const isEditing =
                        (editControls && editControls.style.display !== "none") ||
                        (toggle && toggle.textContent.trim().toLowerCase().includes("close"));
                    deleteDiv.style.display = isEditing ? "flex" : "none";
                };

                const linkId = json.id || json.social_link_id;
                if (linkId) {
                    attachDeleteIcon(linkId);
                } else if (artistSlug) {
                    try {
                        const resLinks = await fetch(`/artist/${artistSlug}/social-links/`);
                        if (resLinks.ok) {
                            const dataLinks = await resLinks.json();
                            const match = (dataLinks.links || []).find(
                                (l) => l.type === selectedType && l.url === url
                            );
                            if (match) {
                                attachDeleteIcon(match.id);
                            }
                        }
                    } catch (err) {
                        console.error(err);
                    }
                }
                linksContainer.appendChild(newLinkLi);

                // Clear the input fields
                socialUrl.value = "";
                typeSelect.selectedIndex = 0;

                // clear empty message if it exists
                const emptyMessage = document.getElementById("empty-message");
                if (emptyMessage) {
                    emptyMessage.remove();
                }

                const helper = document.getElementById("socials-helper");
                if (helper) {
                    helper.remove();
                }
                const helpers = linksContainer.querySelectorAll(".helper-text");
                helpers.forEach((el) => el.remove());
            } catch (error) {
                alert(error);
            }
        });
    }
});
