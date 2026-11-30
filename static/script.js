function searchProducts() {

    const searchInput =
        document.getElementById("searchInput");

    if (!searchInput) {
        return;
    }

    const searchText =
        searchInput.value.toLowerCase();

    const products =
        document.querySelectorAll(".product-card");

    products.forEach(function (product) {

        const productName =
            product.dataset.name.toLowerCase();

        if (productName.includes(searchText)) {

            product.style.display = "";

        } else {

            product.style.display = "none";

        }

    });
}

function filterProducts() {

    const categoryFilter =
        document.getElementById("categoryFilter");

    if (!categoryFilter) {
        return;
    }

    const selectedCategory =
        categoryFilter.value;

    const products =
        document.querySelectorAll(".product-card");

    products.forEach(function (product) {

        const productCategory =
            product.dataset.category;

        if (
            selectedCategory === "all" ||
            productCategory === selectedCategory
        ) {

            product.style.display = "";

        } else {

            product.style.display = "none";

        }

    });
}

function showToast(message) {

    const toast =
        document.createElement("div");

    toast.className =
        "toast-message";

    toast.textContent =
        message;

    document.body.appendChild(toast);


    setTimeout(function () {

        toast.classList.add("show");

    }, 50);


    setTimeout(function () {

        toast.classList.remove("show");

        setTimeout(function () {

            toast.remove();

        }, 300);

    }, 3000);
}
function confirmDelete() {

    return confirm(
        "Are you sure you want to delete this product?"
    );

}
function createCategoryChart() {
    const dataElement =
        document.getElementById("categoryChartData");
    if (!dataElement) {

        console.log(
            "Category chart data not found."
        );

        return;

    }

    const categoryData =
        JSON.parse(
            dataElement.dataset.categoryCounts
        );


    console.log(
        "Category data:",
        categoryData
    );

    const chartCanvas =
        document.getElementById("categoryChart");


    if (!chartCanvas) {

        console.log(
            "Category chart canvas not found."
        );

        return;

    }

    const categories =
        Object.keys(categoryData);

    const counts =
        Object.values(categoryData);

    new Chart(
        chartCanvas,
        {

            type: "bar",

            data: {

                labels: categories,

                datasets: [

                    {

                        label:
                            "Number of Products",

                        data:
                            counts,

                        borderWidth: 1

                    }

                ]

            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                scales: {

                    y: {

                        beginAtZero: true,

                        ticks: {

                            stepSize: 1

                        }

                    }

                },

                plugins: {

                    legend: {

                        display: true

                    }

                }

            }

        }

    );

}

document.addEventListener(
    "DOMContentLoaded",
    function () {

        console.log(
            "ShelfLife JavaScript loaded successfully."
        );
        createCategoryChart();

    }
);