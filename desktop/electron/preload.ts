import { contextBridge, ipcRenderer } from "electron";

contextBridge.exposeInMainWorld("juryMindDesktop", {
  platform: process.platform,
  isDesktop: true,
  getLanAddress: (): Promise<string | null> => ipcRenderer.invoke("jurymind:lan-address"),
});
