document.addEventListener("DOMContentLoaded", () => {
  const checkoutButton = document.getElementById("checkoutButton");
  const payButton = document.getElementById("payButton");
  const cancelButton = document.getElementById("closeCheckout");
  const modal = document.getElementById("checkout-modal");
  const emailInput = document.getElementById("checkout-email");

  const loading = document.getElementById("payment-loading");
  const paymentElementDiv = document.getElementById("payment-element");
  const errorBox = document.getElementById("payment-error");

  let stripe = null;
  let elements = null;
  let paymentElementMounted = false;

  checkoutButton.addEventListener("click", async () => {
    const email = emailInput.value.trim();

    console.log("checkout clicked");
    console.log("email:", email);

    if (!email) {
      alert("Please enter your email address for check out");
      return;
    }

    if (!isValidEmail(email)) {
      alert("Please enter a valid email address");
      return;
    }
    modal.classList.remove("hidden");

    loading.classList.remove("hidden");
    paymentElementDiv.classList.add("hidden");
    payButton.disabled = true;
    errorBox.textContent = "";

    if (paymentElementMounted) {
      loading.classList.add("hidden");
      paymentElementDiv.classList.remove("hidden");
      payButton.disabled = false;
      return;
    }

    try {
      const response = await fetch("/checkout/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
        body: JSON.stringify({
          email: email
        })
      });

      if (!response.ok) {
        throw new Error("Failed to create PaymentIntent");
      }

      const { client_secret } = await response.json();

      stripe = Stripe(PUBLISHABLE_KEY);
      elements = stripe.elements({
        clientSecret: client_secret,
        appearance: {
          theme: "night",
          variables: {
            colorPrimary: "#ff007a",
            colorBackground: "#1a1a1a",
            colorText: "#ffffff",
            colorDanger: "#ff4d4f",
            fontFamily: "Inter, sans-serif",
            borderRadius: "12px",
          },
          rules: {
            ".Input": {
              backgroundColor: "#2a2a2a",
              border: "1px solid #444"
            },
            ".Input:focus": {
              border: "1px solid #ff007a",
              boxShadow: "0 0 0 2px rgba(255,0,122,0.3)"
            },
            ".Label": {
              color: "#cccccc"
            }
          }
        }
      });
      
      const paymentElement = elements.create("payment", {
        layout: "accordion",
      });

      paymentElement.mount("#payment-element");

      paymentElement.on("ready", () => {
        loading.classList.add("hidden");
        paymentElementDiv.classList.remove("hidden");
        payButton.disabled = false;
      });

      paymentElementMounted = true;

    } catch (error) {
      loading.classList.add("hidden");
      errorBox.textContent = "Unable to load payment. Please try again.";
      console.error(error);
    }
  });

  payButton.addEventListener("click", async () => {
    if (!stripe || !elements) return;

    payButton.disabled = true;
    payButton.textContent = "Processing...";

    const result = await stripe.confirmPayment({
      elements,
      confirmParams: {
        return_url: window.location.origin + "/checkout/completed",
      },
    });

    if (result.error) {
      errorBox.textContent = result.error.message;
      payButton.disabled = false;
      payButton.textContent = "Pay now";
    }
  });

  cancelButton.addEventListener("click", () => {
    modal.classList.add("hidden");
    errorBox.textContent = "";
  });
});

function getCsrfToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]")?.value;
}

function isValidEmail(email) {
  const regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return regex.test(email);
}