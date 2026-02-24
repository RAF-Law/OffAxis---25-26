document.addEventListener("DOMContentLoaded", () => {
    flatpickr("#gig-date", {
        enableTime: true,
        dateFormat: "Y-m-d H:i",
        allowInput: true
    });

    bindPreview("gig-photo", "gig-photo-preview");
    bindPreview("venue-photo", "venue-photo-preview");

    bindTemplateDropdown("gig-desc-template", "gig-description");
    bindTemplateDropdown("venue-desc-template", "venue-description");

    initAddressAutocomplete("address-line_1", "address-autocomplete-list");
});

function bindPreview(inputId, imgId) {
    const input = document.getElementById(inputId);
    const img = document.getElementById(imgId);
    if (!input || !img) return;

    input.addEventListener("change", () => {
        const file = input.files && input.files[0];
        if (!file) {
            img.style.display = "none";
            img.src = "";
            return;
        }
        img.src = URL.createObjectURL(file);
        img.style.display = "block";
    });
}

function bindTemplateDropdown(selectId, textareaId) {
    const select = document.getElementById(selectId);
    const textarea = document.getElementById(textareaId);
    if (!select || !textarea) return;

    select.addEventListener("change", () => {
        const templateText = select.value;
        if (!templateText) return;

        if (textarea.value.trim() === "") {
            textarea.value = templateText;
        } else {
            textarea.value = textarea.value.trim() + "\n\n" + templateText;
        }

        select.value = "";
        textarea.focus();
    });
}

function initAddressAutocomplete(inputId, listId) {
    const input = document.getElementById(inputId);
    const list = document.getElementById(listId);
    if (!input || !list) return;

    let debounceTimer = null;

    input.addEventListener("input", () => {
        const query = input.value.trim();
        if (query.length < 3) {
            list.style.display = "none";
            list.innerHTML = "";
            return;
        }

        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            fetch(`https://nominatim.openstreetmap.org/search?format=json&addressdetails=1&limit=5&q=${encodeURIComponent(query)}`, {
                headers: { "Accept-Language": "en" }
            })
                .then(res => res.json())
                .then(results => {
                    list.innerHTML = "";
                    if (!results.length) {
                        list.style.display = "none";
                        return;
                    }

                    results.forEach(place => {
                        const li = document.createElement("li");
                        li.textContent = place.display_name;
                        li.addEventListener("click", () => {
                            const addr = place.address;

                            const line1Parts = [addr.house_number, addr.road].filter(Boolean);
                            document.getElementById("address-line_1").value = line1Parts.join(" ");
                            document.getElementById("address-line_2").value = addr.suburb || addr.neighbourhood || addr.quarter || "";
                            document.getElementById("address-city").value = addr.city || addr.town || addr.village || addr.hamlet || "";
                            document.getElementById("address-state_or_province").value = addr.state || addr.province || addr.region || "";
                            document.getElementById("address-post_code").value = addr.postcode || "";
                            document.getElementById("address-country").value = addr.country || "";

                            list.style.display = "none";
                            list.innerHTML = "";
                        });
                        list.appendChild(li);
                    });

                    list.style.display = "block";
                })
                .catch(() => {
                    list.style.display = "none";
                });
        }, 400);
    });

    document.addEventListener("click", (e) => {
        if (!input.contains(e.target) && !list.contains(e.target)) {
            list.style.display = "none";
        }
    });
}
