figma.showUI(__html__, { width: 420, height: 480, themeColors: true });

let pendingPayload = null;

async function loadSyncPayload({ baseUrl, projectId, token }) {
  const response = await fetch(
    `${baseUrl.replace(/\/$/, "")}/api/backend/integrations/figma/plugin-sync/${projectId}`,
    { headers: { Authorization: `Bearer ${token}` } },
  );
  if (!response.ok) throw new Error(`Vorbis API returned ${response.status}`);
  pendingPayload = await response.json();
  figma.ui.postMessage({
    type: "preview",
    version: pendingPayload.version,
    screenCount: pendingPayload.screens.length,
    screenNames: pendingPayload.screens.map((screen) => screen.name),
  });
}

async function applyPayload() {
  if (!pendingPayload) throw new Error("Load a project before applying it.");
  await figma.loadFontAsync({ family: "Inter", style: "Regular" });
  await figma.loadFontAsync({ family: "Inter", style: "Bold" });

  const managedFrames = [];
  for (const [index, screen] of pendingPayload.screens.entries()) {
    let frame = figma.currentPage.findOne(
      (node) => node.type === "FRAME" && node.getPluginData("vorbisNodeId") === screen.id,
    );
    if (!frame) {
      frame = figma.createFrame();
      frame.x = index * 1320;
      frame.y = 0;
      figma.currentPage.appendChild(frame);
    }

    for (const child of [...frame.children]) {
      if (child.getPluginData("vorbisManaged") === "true") child.remove();
    }

    frame.name = screen.name;
    frame.resize(1200, 800);
    frame.layoutMode = "VERTICAL";
    frame.paddingTop = 48;
    frame.paddingRight = 48;
    frame.paddingBottom = 48;
    frame.paddingLeft = 48;
    frame.itemSpacing = 24;
    frame.fills = [{ type: "SOLID", color: { r: 0.98, g: 0.98, b: 0.965 } }];
    frame.setPluginData("vorbisNodeId", screen.id);
    frame.setPluginData("vorbisVersion", String(pendingPayload.version));

    const title = figma.createText();
    title.fontName = { family: "Inter", style: "Bold" };
    title.fontSize = 32;
    title.characters = screen.name;
    title.setPluginData("vorbisManaged", "true");
    frame.appendChild(title);

    const purpose = figma.createText();
    purpose.fontName = { family: "Inter", style: "Regular" };
    purpose.fontSize = 15;
    purpose.characters = screen.purpose;
    purpose.resize(900, purpose.height);
    purpose.setPluginData("vorbisManaged", "true");
    frame.appendChild(purpose);

    const content = figma.createFrame();
    content.name = "Content";
    content.layoutMode = "HORIZONTAL";
    content.layoutWrap = "WRAP";
    content.itemSpacing = 16;
    content.counterAxisSpacing = 16;
    content.fills = [];
    content.resize(1104, 600);
    content.setPluginData("vorbisManaged", "true");
    frame.appendChild(content);

    for (const component of screen.components) {
      const card = figma.createFrame();
      card.name = component.label;
      card.layoutMode = "VERTICAL";
      card.itemSpacing = 10;
      card.paddingTop = 20;
      card.paddingRight = 20;
      card.paddingBottom = 20;
      card.paddingLeft = 20;
      card.resize(component.type === "table" ? 1070 : 340, component.type === "table" ? 260 : 150);
      card.fills = [{ type: "SOLID", color: { r: 1, g: 1, b: 1 } }];
      card.strokes = [{ type: "SOLID", color: { r: 0.86, g: 0.87, b: 0.84 } }];
      card.setPluginData("vorbisNodeId", component.id);
      card.setPluginData("vorbisManaged", "true");

      const label = figma.createText();
      label.fontName = { family: "Inter", style: "Bold" };
      label.fontSize = 16;
      label.characters = component.label;
      label.setPluginData("vorbisManaged", "true");
      card.appendChild(label);

      const description = figma.createText();
      description.fontName = { family: "Inter", style: "Regular" };
      description.fontSize = 12;
      description.characters = component.description;
      description.setPluginData("vorbisManaged", "true");
      card.appendChild(description);
      content.appendChild(card);
    }
    managedFrames.push(frame);
  }

  figma.currentPage.selection = managedFrames;
  figma.viewport.scrollAndZoomIntoView(managedFrames);
  figma.ui.postMessage({ type: "applied", count: managedFrames.length });
}

figma.ui.onmessage = async (message) => {
  try {
    if (message.type === "load") await loadSyncPayload(message);
    if (message.type === "apply") await applyPayload();
  } catch (error) {
    figma.ui.postMessage({
      type: "error",
      message: error instanceof Error ? error.message : String(error),
    });
  }
};