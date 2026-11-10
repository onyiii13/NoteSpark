import { getApp, getApps, initializeApp } from "https://www.gstatic.com/firebasejs/12.1.0/firebase-app.js";
import { getAuth, onAuthStateChanged, signOut } from "https://www.gstatic.com/firebasejs/12.1.0/firebase-auth.js";

const firebaseConfig = {
  apiKey: "AIzaSyBL53l6q8iLenPMR1I52GEfLgODOVYXS80",
  authDomain: "notespark-968cc.firebaseapp.com",
  projectId: "notespark-968cc",
  storageBucket: "notespark-968cc.firebasestorage.app",
  messagingSenderId: "956755787523",
  appId: "1:956755787523:web:8ca8aee0e6a69630b87336",
  measurementId: "G-R9TNEXXQ78"
};

const app = getApps().some((existingApp) => existingApp.name === "[DEFAULT]")
  ? getApp()
  : initializeApp(firebaseConfig);
const auth = getAuth(app);
const menus = [...document.querySelectorAll("[data-account-menu]")];

function closeMenus(exceptMenu = null) {
  menus.forEach((menu) => {
    if (menu === exceptMenu) return;

    const button = menu.querySelector("[data-account-menu-button]");
    const panel = menu.querySelector("[data-account-menu-panel]");
    panel.classList.add("hidden");
    button.setAttribute("aria-expanded", "false");
  });
}

menus.forEach((menu) => {
  const button = menu.querySelector("[data-account-menu-button]");
  const panel = menu.querySelector("[data-account-menu-panel]");

  button.addEventListener("click", () => {
    const shouldOpen = panel.classList.contains("hidden");
    closeMenus(menu);
    panel.classList.toggle("hidden", !shouldOpen);
    button.setAttribute("aria-expanded", String(shouldOpen));
  });
});

document.addEventListener("click", (event) => {
  if (!event.target.closest("[data-account-menu]")) closeMenus();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeMenus();
});

document.getElementById("notification-button")?.addEventListener("click", () => {
  const profileMenu = document.getElementById("profile-button")?.closest("[data-account-menu]");
  const panel = profileMenu?.querySelector("[data-account-menu-panel]");
  const button = profileMenu?.querySelector("[data-account-menu-button]");
  panel?.classList.add("hidden");
  button?.setAttribute("aria-expanded", "false");
});

const authMenuItems = [...document.querySelectorAll("[data-auth-action]")];

onAuthStateChanged(auth, (user) => {
  window.initNotifications?.(user?.uid ?? null);
  authMenuItems.forEach((item) => {
    item.textContent = user ? "Sign Out" : "Login";
    item.href = user ? "#" : "index-login.html";
  });
});

authMenuItems.forEach((item) => {
  item.addEventListener("click", async (event) => {
    if (!auth.currentUser) return;

    event.preventDefault();
    const errorMessage = item.closest("[data-account-menu]")?.querySelector("[data-auth-error]");
    errorMessage?.classList.add("hidden");

    try {
      await signOut(auth);
      window.navigateWithLoading("index-login.html");
    } catch (error) {
      if (errorMessage) {
        errorMessage.textContent = "Could not sign out. Please try again.";
        errorMessage.classList.remove("hidden");
      }
      console.error("Sign out failed:", error);
    }
  });
});
