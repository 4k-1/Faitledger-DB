document.addEventListener("DOMContentLoaded", () => {
    const modal = document.getElementById("donationModal");
    const openBtn = document.getElementById("btn-new-donation");
    const closeBtn = document.getElementById("modal-close");

    if (!modal) return;

    openBtn?.addEventListener("click", () => {
        modal.style.display = "block";
    });

    closeBtn?.addEventListener("click", () => {
        modal.style.display = "none";
    });

    window.addEventListener("click", (e) => {
        if (e.target === modal) modal.style.display = "none";
    });
});
