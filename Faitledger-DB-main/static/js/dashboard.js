console.log("Dashboard JS Loaded");

document.addEventListener("DOMContentLoaded", () => {
    const searchInput = document.querySelector(".search");
    const rows = document.querySelectorAll("tbody tr");

    if (searchInput) {
        searchInput.addEventListener("keyup", () => {
            const q = searchInput.value.toLowerCase();
            rows.forEach(row => {
                row.style.display = row.innerText.toLowerCase().includes(q)
                    ? ""
                    : "none";
            });
        });
    }
});
