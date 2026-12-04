document.addEventListener("DOMContentLoaded", function () {

    const articlesBody = document.getElementById("knowledge-articles-body");
    const paginationContainer = document.getElementById("knowledge-pagination-container");

    if (!articlesBody || !paginationContainer) {
        return;
    }

    // Escape HTML to prevent unsafe HTML injection
    function escapeHTML(value) {
        const div = document.createElement("div");
        div.textContent = value ?? "";
        return div.innerHTML;
    }

    // Get current filters from the page
    function getCurrentFilters() {

        const params = new URLSearchParams();

        const searchInput = document.querySelector('[name="search"]');
        const statusSelect = document.querySelector('[name="status"]');
        const categorySelect = document.querySelector('[name="category"]');

        params.set("search", searchInput ? searchInput.value.trim() : "");
        params.set("status", statusSelect ? statusSelect.value : "");
        params.set("category", categorySelect ? categorySelect.value : "");

        return params;
    }

    // Fetch articles from Django
    async function loadArticles(page = 1) {

        const params = getCurrentFilters();
        params.set("page", page);

        const url = `${window.location.pathname}?${params.toString()}`;

        try {

            paginationContainer.innerHTML = `
                <div class="kb-loading">
                    Loading articles...
                </div>
            `;

            const response = await fetch(url, {
                method: "GET",
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (!response.ok) {
                throw new Error("Failed to load articles.");
            }

            const data = await response.json();

            renderArticles(data.articles);
            renderPagination(data.pagination);

            // Update browser URL without page reload
            const browserParams = getCurrentFilters();
            browserParams.set("page", page);

            window.history.replaceState(
                {},
                "",
                `${window.location.pathname}?${browserParams.toString()}`
            );

        } catch (error) {

            console.error("Knowledge Base pagination error:", error);

            paginationContainer.innerHTML = `
                <div class="kb-error">
                    Unable to load articles. Please try again.
                </div>
            `;
        }
    }

    // Render article rows
    function renderArticles(articles) {

        if (!articles.length) {

            articlesBody.innerHTML = `
                <tr>
                    <td colspan="6" class="kb-empty-state">
                        No knowledge articles found.
                    </td>
                </tr>
            `;

            return;
        }

        articlesBody.innerHTML = articles.map(article => {

            const statusClass = article.status
                .toLowerCase()
                .replace(/\s+/g, "-");

            return `
                <tr>

                    <td>
                        <div class="kb-article-info">
                            <strong>${escapeHTML(article.title)}</strong>
                            <small>${escapeHTML(article.summary)}</small>
                        </div>
                    </td>

                    <td>
                        ${escapeHTML(article.category)}
                    </td>

                    <td>
                        <span class="kb-status-badge ${escapeHTML(statusClass)}">
                            ${escapeHTML(article.status)}
                        </span>
                    </td>

                    <td>
                        ${escapeHTML(article.author)}
                    </td>

                    <td>
                        ${escapeHTML(article.updated_at)}
                    </td>

                    <td>
                        <div class="kb-actions">

                            <a href="${escapeHTML(article.view_url)}"
                               class="kb-action-btn"
                               title="View Article">
                                <i class="fas fa-eye"></i>
                            </a>

                            <a href="${escapeHTML(article.edit_url)}"
                               class="kb-action-btn"
                               title="Edit Article">
                                <i class="fas fa-edit"></i>
                            </a>

                            <form method="POST"
                                  action="${escapeHTML(article.delete_url)}"
                                  class="kb-delete-form"
                                  onsubmit="return confirm('Are you sure you want to delete this knowledge article? This action cannot be undone.');">

                                <input type="hidden"
                                       name="csrfmiddlewaretoken"
                                       value="${escapeHTML(getCSRFToken())}">

                                <button type="submit"
                                        class="kb-action-btn kb-delete-btn"
                                        title="Delete Article">
                                    <i class="fas fa-trash"></i>
                                </button>

                            </form>

                        </div>
                    </td>

                </tr>
            `;

        }).join("");
    }

    // Get Django CSRF token
    function getCSRFToken() {

        const cookie = document.cookie
            .split("; ")
            .find(row => row.startsWith("csrftoken="));

        return cookie ? decodeURIComponent(cookie.split("=")[1]) : "";
    }

    // Render pagination buttons
    function renderPagination(pagination) {

        if (pagination.total_pages <= 1) {
            paginationContainer.innerHTML = "";
            return;
        }

        let buttons = "";

        // Previous button
        buttons += `
            <button class="kb-page-btn"
                    data-page="${pagination.previous_page ?? ""}"
                    ${!pagination.has_previous ? "disabled" : ""}>
                <i class="fas fa-chevron-left"></i>
                Previous
            </button>
        `;

        // Page numbers
        for (let page = 1; page <= pagination.total_pages; page++) {

            buttons += `
                <button class="kb-page-btn ${page === pagination.current_page ? "active" : ""}"
                        data-page="${page}">
                    ${page}
                </button>
            `;
        }

        // Next button
        buttons += `
            <button class="kb-page-btn"
                    data-page="${pagination.next_page ?? ""}"
                    ${!pagination.has_next ? "disabled" : ""}>
                Next
                <i class="fas fa-chevron-right"></i>
            </button>
        `;

        paginationContainer.innerHTML = `
            <div class="kb-pagination">

                <div class="kb-pagination-info">
                    Page ${pagination.current_page} of ${pagination.total_pages}
                    <span>(${pagination.total_articles} articles)</span>
                </div>

                <div class="kb-pagination-buttons">
                    ${buttons}
                </div>

            </div>
        `;
    }

    // AJAX filter form submission
    const filterForm = document.getElementById("knowledge-filter-form");


    // Auto filter when status or category changes
    const statusSelect = document.querySelector('[name="status"]');
    const categorySelect = document.querySelector('[name="category"]');

    if (statusSelect) {
        statusSelect.addEventListener("change", function () {
            loadArticles(1);
        });
    }

    if (categorySelect) {
        categorySelect.addEventListener("change", function () {
            loadArticles(1);
        });
    }

    // Live search with debounce
    const searchInput = document.querySelector('[name="search"]');
    let searchTimeout;

    if (searchInput) {

        searchInput.addEventListener("input", function () {

            clearTimeout(searchTimeout);

            searchTimeout = setTimeout(function () {

                loadArticles(1);

            }, 500);

        });

    }

    if (filterForm) {

        filterForm.addEventListener("submit", function (event) {

            event.preventDefault();

            loadArticles(1);

        });

    }

    
    // AJAX filter reset
    // AJAX filter reset
    const resetButton = document.getElementById("knowledge-filter-reset");

    if (resetButton) {

        resetButton.addEventListener("click", function (event) {

            event.preventDefault();

            const searchInput = document.querySelector('[name="search"]');
            const statusSelect = document.querySelector('[name="status"]');
            const categorySelect = document.querySelector('[name="category"]');

            // Explicitly clear all filter values
            if (searchInput) {
                searchInput.value = "";
            }

            if (statusSelect) {
                statusSelect.value = "";
            }

            if (categorySelect) {
                categorySelect.value = "";
            }

            // Load unfiltered articles
            loadArticles(1);

        });

    }

    // Pagination click handler
    paginationContainer.addEventListener("click", function (event) {

        const button = event.target.closest(".kb-page-btn");

        if (!button || button.disabled) {
            return;
        }

        const page = button.dataset.page;

        if (page) {
            loadArticles(page);
        }
    });


    // Initial AJAX load
    loadArticles(1);

});