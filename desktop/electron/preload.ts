import { contextBridge } from "electron";

contextBridge.exposeInMainWorld("juryMindDesktop", {
  platform: process.platform,
  isDesktop: true,
});
