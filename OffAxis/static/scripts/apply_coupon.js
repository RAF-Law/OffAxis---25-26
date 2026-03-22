document.addEventListener("DOMContentLoaded", function () {
    const input = document.getElementById("coupon-code");

    input.addEventListener("input", function () {
        let value = input.value.toUpperCase();

        if (value.length > 8) {
            value = value.slice(0, 8);
        }

        input.value = value;
    });

    const applyBtn = document.getElementById("apply-coupon-btn");
    const removeBtn = document.getElementById("remove-coupon-btn");
    const couponDisplay = document.getElementById("coupon-display");
    const couponCode = document.getElementById("coupon-code");

    const subtotalEl = document.getElementById("original_price");
    const discountEl = document.getElementById("discount");
    const totalEl = document.getElementById("total-price");
    const messageEl = document.getElementById("coupon-message");
    const donationEl = document.getElementById("donation");

    function updateDonateSection() {
        const donation = document.querySelector('input[name="donation"]:checked')?.value;

        if (donation === "yes") {
            donationEl.style.display = "block";
        } else {
            donationEl.style.display = "none";
        }

    }

    function setAppliedState(code) {
        input.value = code;
        input.disabled = true;
        applyBtn.style.display = "none";
        removeBtn.style.display = "block";
        couponCode.style.display = "none";
        couponDisplay.style.display = "block";
    }

    function resetState() {
        input.value = "";
        input.disabled = false;
        applyBtn.style.display = "block";
        removeBtn.style.display = "none";
        couponCode.style.display = "block";
        couponDisplay.style.display = "none";
        discountEl.style.display = "none";

        messageEl.innerText = "";
    }

    applyBtn.addEventListener("click", async function () {
        const code = input.value.trim();

        if (!code) return;

        const res = await fetch("/apply_coupon/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCSRFToken()
            },
            body: JSON.stringify({ code })
        });

        const data = await res.json();

        if (data.success) {
            setAppliedState(code);

            subtotalEl.style.display = "block";
            discountEl.style.display = "block";

            subtotalEl.innerText = `Subtotal £${data.subtotal}`;
            discountEl.innerText = `Discount -£${data.discount}`;
            couponDisplay.innerText = `Applied Coupon: ${data.couponcode}`;
            totalEl.innerText = `Total £${data.total}`

            messageEl.innerText = "";
            messageEl.classList.remove("error");

            messageEl.innerText = "Coupon applied";
            messageEl.classList.add("success");

        } else {
            messageEl.innerText = data.error || "Invalid coupon";
            messageEl.classList.add("error");
        }
    });

    removeBtn.addEventListener("click", async function () {
        const res = await fetch("/del_apply_coupon/", {
            method: "POST",
            headers: {
                "X-CSRFToken": getCSRFToken()
            }
        });

        const data = await res.json();

        if (data.success) {
            resetState();
            totalEl.innerText = `Total £${data.total}`
        }
    });
    
    document.querySelectorAll('input[name="donation"]').forEach(el => {
        el.addEventListener("change", async function () {
            const value = this.value;

            const url = value === "yes"
                ? "/donation_on/"
                : "/donation_off/";

            try {
                const res = await fetch(url, {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": getCSRFToken()
                    }
                });

                const data = await res.json();

                if (data.success) {
                    updateDonateSection();
                    totalEl.innerText = `Total £${data.total}`
                } else {
                    console.error("Donation update failed");
                }

            } catch (err) {
                console.error("Donation request error:", err);
            }
        });
    });
});

function getCSRFToken() {
    return document.cookie.split("; ")
        .find(row => row.startsWith("csrftoken"))
        ?.split("=")[1];
}