document.addEventListener("DOMContentLoaded", function () {

    const buttons = document.querySelectorAll(".delete-coupon-btn");

    buttons.forEach(btn => {
        btn.addEventListener("click", function () {

            const couponId = this.dataset.id;
            const code = this.dataset.code;

            const confirmed = confirm(`Delete coupon ${code}?`);

            if (!confirmed) return;

            // 创建 form POST 删除
            const form = document.createElement("form");
            form.method = "POST";
            form.action = `/coupon/${couponId}/delete/`;

            // CSRF
            const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;

            const csrfInput = document.createElement("input");
            csrfInput.type = "hidden";
            csrfInput.name = "csrfmiddlewaretoken";
            csrfInput.value = csrfToken;

            form.appendChild(csrfInput);
            document.body.appendChild(form);
            form.submit();
        });
    });

});