const form = document.querySelector(".login-form");
const password = form.querySelector("#sifre");
const visibilityButton = form.querySelector(".login-visibility");
const showIcon = visibilityButton.querySelector("[data-show-password]");
const hideIcon = visibilityButton.querySelector("[data-hide-password]");
const submitButton = form.querySelector(".login-submit");
const submitLabel = submitButton.querySelector("[data-login-label]");
const submitProgress = submitButton.querySelector("[data-login-progress]");
const submitArrow = submitButton.querySelector("[data-login-arrow]");
const spinner = submitButton.querySelector(".login-spinner");
const status = form.querySelector("[data-login-status]");

function setPasswordVisible(visible) {
    password.type = visible ? "text" : "password";
    visibilityButton.setAttribute("aria-label", visible ? "Şifreyi gizle" : "Şifreyi göster");
    showIcon.hidden = visible;
    hideIcon.hidden = !visible;
}

function setLoading(loading) {
    submitButton.disabled = loading;
    submitButton.setAttribute("aria-busy", String(loading));
    submitLabel.hidden = loading;
    submitProgress.hidden = !loading;
    submitArrow.hidden = loading;
    spinner.hidden = !loading;
    status.textContent = loading ? "Giriş yapılıyor…" : "";
}

visibilityButton.hidden = false;
visibilityButton.addEventListener("click", () => setPasswordVisible(password.type === "password"));
form.addEventListener("submit", (event) => {
    if (submitButton.disabled) {
        event.preventDefault();
        return;
    }
    setPasswordVisible(false);
    setLoading(true);
});
window.addEventListener("pageshow", () => {
    setPasswordVisible(false);
    setLoading(false);
});
