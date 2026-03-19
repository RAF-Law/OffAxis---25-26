document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("artist-profile-root");
  if (!root) return;

  const artistSlug = root.getAttribute("data-artist-slug") || "";
  const addGenreUrl = root.getAttribute("data-add-genre-url") || "";
  const clearGenresUrl = root.getAttribute("data-clear-genres-url") || "";
  const socialLinksUrl = root.getAttribute("data-artist-social-links-url") || "";
  const csrfToken = root.getAttribute("data-csrf-token") || "";

  const setArtistSlugOnControls = () => {
    const genreSelect = document.getElementById("genre");
    const addBtn = document.getElementById("add-genre-button");
    const clearBtn = document.getElementById("clear-genres-button");

    if (genreSelect) genreSelect.setAttribute("data-artist-slug", artistSlug);
    if (addBtn) addBtn.setAttribute("data-artist-slug", artistSlug);
    if (clearBtn) clearBtn.setAttribute("data-artist-slug", artistSlug);
  };

  const updateSocialsHelper = () => {
    const linksContainer = document.getElementById("link-container");
    if (!linksContainer) return;

    const links = linksContainer.querySelectorAll("li a");
    const hasLinks =
      linksContainer.querySelectorAll(".link-item").length > 0 || links.length > 0;
    const helper = document.getElementById("socials-helper");

    if (hasLinks) {
      if (helper) helper.remove();

      const helpers = linksContainer.querySelectorAll(".helper-text");
      helpers.forEach((el) => el.remove());

      links.forEach((link) => {
        const li = link.closest("li");
        if (li && !li.classList.contains("link-item")) {
          li.classList.add("link-item");
        }

        const img = link.querySelector("img.social-logo");
        if (!img) {
          const text = link.textContent.trim();
          if (!text) return;

          link.textContent = "";
          const iconMap = {
            Spotify: "/static/icons/spotify.png",
            Instagram: "/static/icons/insta.png",
            Facebook: "/static/icons/facebook.png",
            YouTube: "/static/icons/youtube.png",
            Youtube: "/static/icons/youtube.png",
          };

          const newImg = document.createElement("img");
          newImg.className = "social-logo";
          newImg.alt = text;
          newImg.src = iconMap[text] || "/static/icons/user.svg";
          newImg.style.width = "32px";
          newImg.style.height = "32px";
          link.appendChild(newImg);
        }
      });
      return;
    }

    if (!helper) {
      const newHelper = document.createElement("li");
      newHelper.className = "helper-text";
      newHelper.id = "socials-helper";
      newHelper.innerText = "Add a social link to help fans find you.";
      linksContainer.appendChild(newHelper);
    }
  };

  const updateGenresHelper = () => {
    const tags = document.getElementById("genre-tags");
    if (!tags) return;

    const hasGenres = tags.querySelectorAll(".genre").length > 0;
    const helper = document.getElementById("genres-helper");

    if (hasGenres) {
      if (helper) helper.remove();
      return;
    }

    if (!helper) {
      const newHelper = document.createElement("div");
      newHelper.className = "helper-text";
      newHelper.id = "genres-helper";
      newHelper.innerText = "Add your first genre so fans know your style.";
      tags.appendChild(newHelper);
    }
  };

  const syncSocialDeleteIcons = async (isOpen) => {
    if (!isOpen || !socialLinksUrl) return;

    const linksContainer = document.getElementById("link-container");
    if (!linksContainer) return;

    try {
      const res = await fetch(socialLinksUrl);
      if (!res.ok) return;

      const data = await res.json();
      if (!data.links) return;

      for (const linkData of data.links) {
        const anchors = linksContainer.querySelectorAll("li a");
        for (const a of anchors) {
          const text = a.textContent.trim().toLowerCase();
          const href = a.getAttribute("href") || "";
          const matchesType = text === linkData.type.toLowerCase();
          const matchesUrl = href === linkData.url;
          if (!matchesType && !matchesUrl) continue;

          const li = a.closest("li");
          if (!li) continue;
          li.classList.add("link-item");

          let del = li.querySelector(".delete-social-link");
          if (!del) {
            del = document.createElement("div");
            del.className = "delete-social-link edit-only";
            del.setAttribute("data-social-link-id", linkData.id);
            del.setAttribute("data-social-type", linkData.type);
            del.setAttribute("data-social-url", linkData.url);
            del.setAttribute("data-artist-slug", artistSlug);

            const img = document.createElement("img");
            img.src = "/static/icons/trash.svg";
            img.alt = "Delete";
            img.className = "delete-icon";
            del.appendChild(img);
            li.appendChild(del);
          } else {
            del.setAttribute("data-social-link-id", linkData.id);
            del.setAttribute("data-social-type", linkData.type);
            del.setAttribute("data-social-url", linkData.url);
            del.setAttribute("data-artist-slug", artistSlug);
          }
        }
      }
    } catch (error) {
      console.error(error);
    }
  };

  const setupEditToggle = () => {
    const toggle = document.getElementById("edit-profile-toggle");
    if (!toggle) return;

    let isOpen = false;

    const setState = () => {
      const editables = document.querySelectorAll(".edit-only");
      for (const el of editables) {
        if (el.classList.contains("delete-social-link")) {
          el.style.display = isOpen ? "flex" : "none";
          continue;
        }
        el.style.display = isOpen ? "block" : "none";
      }
      toggle.textContent = isOpen ? "Close Editing" : "Edit Profile";
    };

    setState();
    updateSocialsHelper();
    updateGenresHelper();
    syncSocialDeleteIcons(isOpen);

    toggle.addEventListener("click", () => {
      isOpen = !isOpen;
      setState();
      updateSocialsHelper();
      updateGenresHelper();
      syncSocialDeleteIcons(isOpen);
    });
  };

  const setupGenreButtons = () => {
    const addBtn = document.getElementById("add-genre-button");
    const clearBtn = document.getElementById("clear-genres-button");

    if (addBtn) {
      addBtn.addEventListener("click", async (event) => {
        event.preventDefault();
        event.stopImmediatePropagation();

        const select = document.getElementById("genre");
        const selectedGenre = select ? select.value : "";
        const selectedArtistSlug =
          addBtn.getAttribute("data-artist-slug") ||
          (select ? select.getAttribute("data-artist-slug") : "");

        if (!selectedArtistSlug) {
          alert("Missing artist slug.");
          return;
        }
        if (!addGenreUrl) return;

        const res = await fetch(addGenreUrl, {
          method: "POST",
          headers: { "X-CSRFToken": csrfToken },
          body: new URLSearchParams({
            genre: selectedGenre,
            artist_slug: selectedArtistSlug,
          }),
        });

        const data = await res.json();
        if (!data.success) return;

        const tags = document.getElementById("genre-tags");
        if (!tags) return;

        const existing = tags.querySelectorAll(".genre");
        for (const genreEl of existing) {
          if (
            genreEl.innerText.trim().toLowerCase() ===
            selectedGenre.trim().toLowerCase()
          ) {
            return;
          }
        }

        const emptyMessage = tags.querySelector(":scope > div:not(.genre)");
        if (emptyMessage) emptyMessage.remove();

        const helper = document.getElementById("genres-helper");
        if (helper) helper.remove();

        const newGenreDiv = document.createElement("div");
        newGenreDiv.className = "genre";
        newGenreDiv.innerText = selectedGenre;
        tags.appendChild(newGenreDiv);
      });
    }

    if (clearBtn) {
      clearBtn.addEventListener("click", async (event) => {
        event.preventDefault();
        event.stopImmediatePropagation();

        const select = document.getElementById("genre");
        const selectedArtistSlug =
          clearBtn.getAttribute("data-artist-slug") ||
          (select ? select.getAttribute("data-artist-slug") : "");

        if (!selectedArtistSlug) {
          alert("Missing artist slug.");
          return;
        }
        if (!clearGenresUrl) return;

        const res = await fetch(clearGenresUrl, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrfToken,
            "Content-Type": "application/x-www-form-urlencoded",
          },
          body: "artist_slug=" + encodeURIComponent(selectedArtistSlug),
        });

        const data = await res.json();
        if (!data.success) return;

        const tags = document.getElementById("genre-tags");
        if (tags) {
          tags.innerHTML =
            '<div class="helper-text" id="genres-helper">Add your first genre so fans know your style.</div>';
        }
      });
    }
  };

  setArtistSlugOnControls();
  setupEditToggle();
  setupGenreButtons();
});
