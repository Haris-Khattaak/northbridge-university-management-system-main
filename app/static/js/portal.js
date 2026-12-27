function toggleSidebar() {
  const sidebar = document.getElementById("portalSidebar");
  if (sidebar) {
    sidebar.classList.toggle("open");
  }
}

function openPayModal(invoiceId, invoiceNumber, description, balanceDue) {
  const modal = document.getElementById("payModal");
  const form = document.getElementById("payForm");
  if (!modal || !form) return;

  form.action = `/student/fees/pay/${invoiceId}`;
  document.getElementById("modalInvoiceNo").textContent = invoiceNumber;
  document.getElementById("modalInvoiceDesc").textContent = description;
  document.getElementById("modalAmountInput").value = balanceDue.toFixed(2);
  document.getElementById("modalAmountInput").max = balanceDue.toFixed(2);
  modal.classList.add("open");
}

function closePayModal() {
  const modal = document.getElementById("payModal");
  if (modal) {
    modal.classList.remove("open");
  }
}

function fillDemoLogin(email, password) {
  const emailInput = document.getElementById("loginEmail");
  const passInput = document.getElementById("loginPassword");
  if (emailInput && passInput) {
    emailInput.value = email;
    passInput.value = password;
  }
}

document.addEventListener("keydown", function (e) {
  if (e.key === "Escape") {
    closePayModal();
  }
});
