import { getApp, getApps, initializeApp } from "https://www.gstatic.com/firebasejs/12.1.0/firebase-app.js";
import { getAuth, onAuthStateChanged } from "https://www.gstatic.com/firebasejs/12.1.0/firebase-auth.js";

const firebaseConfig = {
    apiKey: "AIzaSyBL53l6q8iLenPMR1I52GEfLgODOVYXS80",
    authDomain: "notespark-968cc.firebaseapp.com",
    projectId: "notespark-968cc",
    storageBucket: "notespark-968cc.firebasestorage.app",
    messagingSenderId: "956755787523",
    appId: "1:956755787523:web:8ca8aee0e6a69630b87336",
    measurementId: "G-R9TNEXXQ78"
};

const app = getApps().some(existingApp => existingApp.name === "[DEFAULT]")
    ? getApp()
    : initializeApp(firebaseConfig);
const auth = getAuth(app);
const apiBaseUrl = (window.NOTESPARK_API_BASE_URL || "").replace(/\/+$/, "");

function currentUser() {
    if (auth.currentUser) return Promise.resolve(auth.currentUser);
    return new Promise(resolve => {
        const unsubscribe = onAuthStateChanged(auth, user => {
            unsubscribe();
            resolve(user);
        });
    });
}

window.NSBackendRequest = async function (path, options = {}) {
    if (!apiBaseUrl) {
        throw new Error(
            "The backend is not deployed; generation and cloud playback are unavailable in this static preview."
        );
    }

    const user = await currentUser();
    if (!user) throw new Error("Sign in to use NoteSpark's video services.");

    const headers = new Headers(options.headers || {});
    headers.set("Authorization", `Bearer ${await user.getIdToken()}`);
    return fetch(new URL(path, `${apiBaseUrl}/`), { ...options, headers });
};

window.NSBackendCatalogReady = (async function () {
    try {
        if (!apiBaseUrl) return window.VIDEOS;

        const user = await currentUser();
        if (!user) return window.VIDEOS;

        const [catalogResponse, generatedResponse] = await Promise.all([
            window.NSBackendRequest("/video-catalog"),
            window.NSBackendRequest("/generated-videos")
        ]);
        if (!catalogResponse.ok || !generatedResponse.ok) {
            const response = !catalogResponse.ok ? catalogResponse : generatedResponse;
            throw new Error(`Video catalogue request failed (${response.status}).`);
        }
        const [catalog, generated] = await Promise.all([
            catalogResponse.json(),
            generatedResponse.json()
        ]);
        if (
            catalog.status !== "success"
            || generated.status !== "success"
            || !Array.isArray(catalog.videos)
            || !Array.isArray(generated.videos)
        ) {
            throw new Error("The video catalogue returned an invalid response.");
        }

        const courseVideos = catalog.videos.map(item => ({
            ...item,
            src: `/video-playback/${encodeURIComponent(item.id)}`,
            thumbnail: item.thumbnail_url || "",
            desc: item.description || "",
            duration: item.duration_seconds || 0,
            sceneCount: item.scene_count || 0,
            source: "predefined"
        }));
        const generatedVideos = generated.videos.map(item => ({
            ...item,
            src: `/video-playback/${encodeURIComponent(item.id)}`,
            desc: item.description || "",
            duration: item.duration_seconds || 0,
            sceneCount: item.scene_count || 0
        }));
        window.VIDEOS = [...courseVideos, ...generatedVideos];
        window.dispatchEvent(new CustomEvent("notespark:catalog-updated"));
        return window.VIDEOS;
    } catch (error) {
        console.error("Could not load generated videos from the backend:", error);
        return window.VIDEOS;
    } finally {
        window.dispatchEvent(new CustomEvent("notespark:catalog-ready"));
    }
})();
