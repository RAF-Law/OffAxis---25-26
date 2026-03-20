document.addEventListener("DOMContentLoaded", function () {

    const radios = document.querySelectorAll("input[name='type']");
    const suffix = document.getElementById("discount-suffix");

    function updateSuffix() {
        const selected = document.querySelector("input[name='type']:checked");

        if (!selected) return;

        if (selected.value === "percentage") {
            suffix.textContent = "%";
        } else {
            suffix.textContent = "£";
        }
    }

    updateSuffix();

    radios.forEach(radio => {
        radio.addEventListener("change", updateSuffix);
    });

    const input = document.querySelector("input[name='num']");
    input.addEventListener("input", (e) => {
    e.target.value = e.target.value
        .replace(/[^\d.]/g, "")
        .replace(/(\..*?)\..*/g, "$1")
        .replace(/^(\d*\.\d{0,2}).*$/, "$1");
    });

    const code_input = document.querySelector("input[name='code']");

    code_input.addEventListener("input", (e) => {
        e.target.value = e.target.value.toUpperCase();
    });

    flatpickr("#coupon-expires", {
        enableTime: true,
        dateFormat: "Y-m-d H:i",
        clickOpens: true,
        minDate: new Date()
    });
});