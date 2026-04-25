// Sidebar toggle (if you want a hamburger later)
console.log("Base JS Loaded");

// Dropdown toggle behavior
document.addEventListener("DOMContentLoaded", () => {
    const dropdownBtn = document.querySelector(".dropdown-btn");
    dropdownBtn?.addEventListener("click", () => {
        alert("Church selection dropdown clicked!");
    });
    
    // Table search inputs: support inputs with class 'donation-search' or 'table-search'
    function attachTableSearch(input) {
        const card = input.closest('.card') || input.closest('div') || document;
        const table = card.querySelector('table');
        if (!table) return;

        input.addEventListener('input', () => {
            const q = input.value.trim().toLowerCase();
            const rows = table.tBodies[0]?.rows || table.rows;
            for (let i = 0; i < rows.length; i++) {
                const row = rows[i];
                const text = row.textContent.toLowerCase();
                row.style.display = q === '' || text.indexOf(q) !== -1 ? '' : 'none';
            }
        });
    }

    document.querySelectorAll('.donation-search, .table-search').forEach(inp => attachTableSearch(inp));
});
