// Get elements
const avatarBtn = document.getElementById("avatarBtn");
const profileModal = document.getElementById("profileModal");
const closeModal = document.getElementById("closeModal");

// Open modal when avatar is clicked
if (avatarBtn) {
  avatarBtn.addEventListener("click", () => {
    profileModal.style.display = "flex";
  });
}

// Close modal when × clicked
if (closeModal) {
  closeModal.addEventListener("click", () => {
    profileModal.style.display = "none";
  });
}

// Close modal when clicking outside modal box
window.addEventListener("click", (e) => {
  if (e.target === profileModal) {
    profileModal.style.display = "none";
  }
});
