import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";
import { createVyuhTools } from "./tools.js";

export default definePluginEntry({
  id: "vyuh",
  name: "Vyuh Mail",
  description: "Give your agent its own email inbox: read allowlisted mail, reply, send and trash.",
  register(api) {
    for (const tool of createVyuhTools(() => api.pluginConfig)) api.registerTool(tool);
  },
});
