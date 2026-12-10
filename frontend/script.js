const API = "http://127.0.0.1:8000";

let token = localStorage.getItem("amul_token");
let currentUser = null;


// ==========================================
// COMMON FUNCTIONS
// ==========================================

function headers() {
    return {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
    };
}

function showMessage(id, message) {
    document.getElementById(id).textContent = message;
}


// ==========================================
// LOGIN
// ==========================================

document.getElementById("loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();

    try {
        const response = await fetch(`${API}/auth/login`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                email: document.getElementById("email").value,
                password: document.getElementById("password").value
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Login failed");
        }

        token = data.access_token;
        localStorage.setItem("amul_token", token);

        await showDashboard();

    } catch (error) {
        showMessage("loginMessage", error.message);
    }
});


// ==========================================
// CUSTOMER REGISTRATION
// ==========================================

document.getElementById("registerForm").addEventListener("submit", async (e) => {
    e.preventDefault();

    try {
        const response = await fetch(`${API}/register`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                full_name: document.getElementById("regName").value,
                email: document.getElementById("regEmail").value,
                password: document.getElementById("regPassword").value
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Registration failed");
        }

        showMessage("registerMessage", "Registration successful! Now login.");
        document.getElementById("registerForm").reset();

    } catch (error) {
        showMessage("registerMessage", error.message);
    }
});


// ==========================================
// SHOW DASHBOARD
// ==========================================

async function showDashboard() {
    try {
        const response = await fetch(`${API}/users/me`, {
            headers: headers()
        });

        if (!response.ok) {
            logout();
            return;
        }

        currentUser = await response.json();

        document.getElementById("loginSection").hidden = true;
        document.getElementById("dashboard").hidden = false;
        document.getElementById("logoutBtn").hidden = false;

        document.getElementById("welcome").textContent =
            `Welcome ${currentUser.full_name} (${currentUser.role})`;

        document.getElementById("customerPanel").hidden =
            currentUser.role !== "customer";

        document.getElementById("managerPanel").hidden =
            currentUser.role !== "parlour_manager";

        document.getElementById("adminPanel").hidden =
            currentUser.role !== "admin";

        if (document.getElementById("filePanel")) document.getElementById("filePanel").hidden =
            !["admin", "parlour_manager"].includes(currentUser.role);

        if (currentUser.role === "customer") {
            await loadProducts();
            await loadOrders();
        }

        if (currentUser.role === "parlour_manager") {
            await loadOrders();
            await loadComplaints();

            document.getElementById("uploadParlourId").value =
                currentUser.parlour_id || "";
            document.getElementById("uploadParlourId").readOnly = true;

            document.getElementById("downloadParlourId").value =
                currentUser.parlour_id || "";
            document.getElementById("downloadParlourId").readOnly = true;
        }

        if (currentUser.role === "admin") {
            await loadOrders();
            await loadComplaints();
            await loadAnalytics();
        }

    } catch (error) {
        alert("Backend connection failed: " + error.message);
    }
}


// ==========================================
// LOAD PRODUCTS
// ==========================================

async function loadProducts() {
    try {
        const response = await fetch(`${API}/products`, {
            headers: headers()
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Products could not load");
        }

        document.getElementById("products").innerHTML =
            data.map(p => `
                <div class="item">
                    <strong>${escapeHTML(p.name)}</strong>
                    <p>Product ID: ${p.id}</p>
                    <p>Price: ₹${p.price_inr}</p>
                    <p>Stock: ${p.stock}</p>
                    <p>Parlour ID: ${p.parlour_id}</p>
                </div>
            `).join("");

    } catch (error) {
        document.getElementById("products").textContent = error.message;
    }
}


// ==========================================
// ADMIN ADD PRODUCT
// ==========================================

document.getElementById("productForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();

    const product = {
        parlour_id: Number(document.getElementById("productParlourId").value),
        name: document.getElementById("productName").value.trim(),
        category: document.getElementById("productCategory").value.trim(),
        price_inr: Number(document.getElementById("productPrice").value),
        stock: Number(document.getElementById("productStock").value)
    };

    if (
        !Number.isInteger(product.parlour_id) ||
        product.parlour_id < 1 ||
        !product.name ||
        !product.category ||
        !Number.isInteger(product.price_inr) ||
        product.price_inr <= 0 ||
        !Number.isInteger(product.stock) ||
        product.stock < 0
    ) {
        showMessage("productMessage", "Please enter valid product details.");
        return;
    }

    try {
        const response = await fetch(`${API}/products`, {
            method: "POST",
            headers: headers(),
            body: JSON.stringify(product)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Product could not be added");
        }

        showMessage(
            "productMessage",
            `Product added successfully! Product ID: ${data.id}`
        );

        document.getElementById("productForm").reset();

    } catch (error) {
        showMessage("productMessage", error.message);
    }
});


// ==========================================
// PLACE ORDER
// ==========================================

document.getElementById("orderForm").addEventListener("submit", async (e) => {
    e.preventDefault();

    const parlour_id = Number(document.getElementById("parlourId").value);
    const pickup_slot = document.getElementById("pickupSlot").value;

    let items;

    try {
        items = document.getElementById("orderItems").value
            .split(",")
            .map(value => {
                const parts = value.trim().split(":");

                if (parts.length !== 2) {
                    throw new Error("Use format: 1:2, 2:1");
                }

                const product_id = Number(parts[0]);
                const quantity = Number(parts[1]);

                if (!Number.isInteger(product_id) ||
                    !Number.isInteger(quantity)) {
                    throw new Error("Product ID and quantity must be numbers");
                }

                return {product_id, quantity};
            });

    } catch (error) {
        showMessage("orderMessage", error.message);
        return;
    }

    try {
        const response = await fetch(`${API}/orders`, {
            method: "POST",
            headers: headers(),
            body: JSON.stringify({parlour_id, pickup_slot, items})
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Order failed");
        }

        showMessage("orderMessage", `Order placed! Order ID: ${data.id}`);

        document.getElementById("orderForm").reset();

        await loadProducts();
        await loadOrders();

    } catch (error) {
        showMessage("orderMessage", error.message);
    }
});


// ==========================================
// LOAD ORDERS
// ==========================================

async function loadOrders() {
    try {
        const response = await fetch(`${API}/orders`, {
            headers: headers()
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Orders could not load");
        }

        let target = "orders";

        if (currentUser.role === "admin") {
            target = "adminOrders";
        } else if (currentUser.role === "parlour_manager") {
            target = "managerOrders";
        }

        document.getElementById(target).innerHTML =
            data.map(order => {
                let actions = "";

                if (currentUser.role === "customer" &&
                    order.status === "placed") {
                    actions = `
                        <button onclick="updateOrder(${order.id}, 'cancelled')">
                            Cancel Order
                        </button>`;
                }

                if (currentUser.role === "parlour_manager") {
                    const next = {
                        placed: ["accepted", "cancelled"],
                        accepted: ["preparing", "cancelled"],
                        preparing: ["ready"]
                    };

                    actions = (next[order.status] || []).map(status => `
                        <button onclick="updateOrder(${order.id}, '${status}')">
                            ${status}
                        </button>
                    `).join("");
                }

                if (currentUser.role === "admin" && order.status === "ready") {
                    actions = `
                        <button onclick="updateOrder(${order.id}, 'collected')">
                            collected
                        </button>`;
                }

                return `
                    <div class="item">
                        <strong>Order #${order.id}</strong>
                        <p>Customer ID: ${order.customer_id}</p>
                        <p>Parlour ID: ${order.parlour_id}</p>
                        <p>Status: ${escapeHTML(order.status)}</p>
                        <p>Total: ₹${order.total_inr}</p>
                        <p>Pickup: ${escapeHTML(order.pickup_slot)}</p>
                        ${actions}
                    </div>
                `;
            }).join("") || "No orders found";

    } catch (error) {
        console.error(error);
    }
}


// ==========================================
// UPDATE ORDER STATUS
// ==========================================

async function updateOrder(orderId, status) {
    try {
        const response = await fetch(`${API}/orders/${orderId}/status`, {
            method: "PATCH",
            headers: headers(),
            body: JSON.stringify({status})
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Status update failed");
        }

        await loadOrders();

        if (status === "ready") {
            alert("Order marked ready.");
        }

    } catch (error) {
        alert(error.message);
    }
}


// ==========================================
// SUBMIT COMPLAINT
// ==========================================

document.getElementById("complaintForm").addEventListener("submit", async (e) => {
    e.preventDefault();

    try {
        const response = await fetch(`${API}/complaints`, {
            method: "POST",
            headers: headers(),
            body: JSON.stringify({
                parlour_id: Number(
                    document.getElementById("complaintParlour").value
                ),
                text: document.getElementById("complaintText").value
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Complaint failed");
        }

        showMessage(
            "complaintMessage",
            `Complaint submitted! Category: ${data.category}, Priority: ${data.priority}`
        );

        document.getElementById("complaintForm").reset();

    } catch (error) {
        showMessage("complaintMessage", error.message);
    }
});


// ==========================================
// LOAD COMPLAINTS
// ==========================================

async function loadComplaints() {
    try {
        const response = await fetch(`${API}/complaints`, {
            headers: headers()
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Complaints could not load");
        }

        const target = currentUser.role === "admin"
            ? "adminComplaints"
            : "managerComplaints";

        document.getElementById(target).innerHTML =
            data.map(c => `
                <div class="item">
                    <strong>Complaint #${c.id}</strong>
                    <p>${escapeHTML(c.text)}</p>
                    <p>Category: ${escapeHTML(c.category)}</p>
                    <p>Priority: ${escapeHTML(c.priority)}</p>
                    <p>Status: ${escapeHTML(c.status)}</p>

                    <button onclick="updateComplaint(${c.id}, 'in_progress')">
                        In Progress
                    </button>

                    <button onclick="updateComplaint(${c.id}, 'resolved')">
                        Resolve
                    </button>
                </div>
            `).join("") || "No complaints found";

    } catch (error) {
        console.error(error);
    }
}


// ==========================================
// UPDATE COMPLAINT STATUS
// ==========================================

async function updateComplaint(id, status) {
    try {
        const response = await fetch(`${API}/complaints/${id}/status`, {
            method: "PATCH",
            headers: headers(),
            body: JSON.stringify({status})
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Complaint update failed");
        }

        await loadComplaints();

    } catch (error) {
        alert(error.message);
    }
}


// ==========================================
// ADMIN REVENUE ANALYTICS
// ==========================================

async function loadAnalytics() {
    try {
        const response = await fetch(`${API}/admin/analytics/parlours`, {
            headers: headers()
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Analytics could not load");
        }

        document.getElementById("analytics").innerHTML =
            data.map(row => `
                <div class="item">
                    <strong>Parlour ID: ${row.parlour_id}</strong>
                    <p>Completed Orders: ${row.completed_orders}</p>
                    <p>Revenue: ₹${row.revenue_inr}</p>
                    <p>Average Order: ₹${row.average_order_value ?? "N/A"}</p>
                </div>
            `).join("") || "No analytics found";

    } catch (error) {
        document.getElementById("analytics").textContent = error.message;
    }
}


// ==========================================
// FILE UPLOAD
// ==========================================

document.getElementById("uploadForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();

    const parlourId = Number(
        document.getElementById("uploadParlourId").value
    );

    const file = document.getElementById("uploadFile").files[0];

    if (!file) {
        showMessage("uploadMessage", "Please select a file.");
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
        const response = await fetch(
            `${API}/parlours/${parlourId}/files`,
            {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`
                },
                body: formData
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Upload failed");
        }

        showMessage("uploadMessage", `Upload successful: ${data.filename}`);

        document.getElementById("uploadForm").reset();

        if (currentUser.role === "parlour_manager") {
            document.getElementById("uploadParlourId").value =
                currentUser.parlour_id;
        }

    } catch (error) {
        showMessage("uploadMessage", error.message);
    }
});


// ==========================================
// FILE DOWNLOAD
// ==========================================

document.getElementById("downloadForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();

    const parlourId = Number(
        document.getElementById("downloadParlourId").value
    );

    const filename = document.getElementById("downloadFilename").value.trim();

    if (!filename) {
        showMessage("downloadMessage", "Please enter filename.");
        return;
    }

    try {
        const response = await fetch(
            `${API}/parlours/${parlourId}/files/${encodeURIComponent(filename)}`,
            {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Download failed");
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");
        link.href = url;
        link.download = filename;

        document.body.appendChild(link);
        link.click();
        link.remove();

        URL.revokeObjectURL(url);

        showMessage("downloadMessage", "Download started successfully.");

    } catch (error) {
        showMessage("downloadMessage", error.message);
    }
});


// ==========================================
// BASIC HTML ESCAPING
// ==========================================

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}


// ==========================================
// LOGOUT
// ==========================================

function logout() {
    localStorage.removeItem("amul_token");

    token = null;
    currentUser = null;

    document.getElementById("dashboard").hidden = true;
    document.getElementById("loginSection").hidden = false;
    document.getElementById("logoutBtn").hidden = true;
}


// ==========================================
// RESTORE LOGIN
// ==========================================

if (token) {
    showDashboard();
}
