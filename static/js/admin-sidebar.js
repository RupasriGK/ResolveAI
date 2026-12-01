
document.addEventListener("DOMContentLoaded", function () {

    const sidebar = document.getElementById("adminSidebar");
    const menuToggle = document.getElementById("adminMenuToggle");
    const overlay = document.getElementById("adminSidebarOverlay");

    if (!sidebar || !menuToggle || !overlay) {
        return;
    }

    // Open sidebar
    function openSidebar() {
        sidebar.classList.add("open");
        overlay.classList.add("show");
        document.body.style.overflow = "hidden";
    }

    // Close sidebar
    function closeSidebar() {
        sidebar.classList.remove("open");
        overlay.classList.remove("show");
        document.body.style.overflow = "";
    }

    // Toggle sidebar using menu button
    menuToggle.addEventListener("click", function () {
        const isOpen = sidebar.classList.contains("open");

        if (isOpen) {
            closeSidebar();
        } else {
            openSidebar();
        }
    });

    // Close when overlay is clicked
    overlay.addEventListener("click", closeSidebar);

    // Close when a navigation link is clicked on mobile
    const navLinks = sidebar.querySelectorAll(".admin-nav-link");

    navLinks.forEach(function (link) {
        link.addEventListener("click", function () {
            if (window.innerWidth <= 768) {
                closeSidebar();
            }
        });
    });

    // Close sidebar when Escape key is pressed
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            closeSidebar();
        }
    });

    // Reset mobile sidebar when resizing to desktop
    window.addEventListener("resize", function () {
        if (window.innerWidth > 768) {
            closeSidebar();
        }
    });

});
