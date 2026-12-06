import { app, BrowserWindow, ipcMain, session, shell } from "electron";
import os from "node:os";
import path from "node:path";

const DEV_SERVER_URL = process.env.VITE_DEV_SERVER_URL;

/** First non-internal IPv4 address, used so a phone on the same network can reach the backend. */
function findLanIpv4(): string | null {
  for (const infos of Object.values(os.networkInterfaces())) {
    for (const info of infos ?? []) {
      const family = String(info.family);
      if ((family === "IPv4" || family === "4") && !info.internal) return info.address;
    }
  }
  return null;
}

function createWindow(): void {
  const win = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1100,
    minHeight: 700,
    title: "JuryMind AI",
    backgroundColor: "#020617",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  win.webContents.setWindowOpenHandler(({ url }) => {
    void shell.openExternal(url);
    return { action: "deny" };
  });

  if (DEV_SERVER_URL) {
    void win.loadURL(DEV_SERVER_URL);
  } else {
    void win.loadFile(path.join(__dirname, "..", "dist", "index.html"));
  }
}

app.whenReady().then(() => {
  // Le renderer capte le micro (getUserMedia) pour la transcription live.
  // Seule la permission média audio est accordée ; la vidéo est refusée.
  session.defaultSession.setPermissionRequestHandler((_webContents, permission, callback, details) => {
    if (permission !== "media") {
      callback(false);
      return;
    }
    // mediaTypes n'existe que sur MediaAccessPermissionRequest : on teste la présence avant de lire.
    const mediaTypes = "mediaTypes" in details ? (details.mediaTypes ?? []) : [];
    callback(!mediaTypes.includes("video"));
  });
  session.defaultSession.setPermissionCheckHandler((_webContents, permission) => permission === "media");

  ipcMain.handle("jurymind:lan-address", () => findLanIpv4());
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
