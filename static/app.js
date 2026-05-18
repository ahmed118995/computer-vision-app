const input = document.querySelector("#imageInput");
const button = document.querySelector("#analyzeButton");
const statusText = document.querySelector("#status");
const preview = document.querySelector("#preview");
const overlay = document.querySelector("#overlay");
const emptyState = document.querySelector("#emptyState");
const summary = document.querySelector("#summary");
const brightness = document.querySelector("#brightness");
const contrast = document.querySelector("#contrast");
const edges = document.querySelector("#edges");
const colors = document.querySelector("#colors");
const regions = document.querySelector("#regions");

let selectedFile = null;
let latestRegions = [];
let latestImageSize = null;

input.addEventListener("change", () => {
  selectedFile = input.files[0] || null;
  statusText.textContent = "";
  statusText.classList.remove("error");
  latestRegions = [];
  latestImageSize = null;
  drawRegions();

  if (!selectedFile) {
    preview.removeAttribute("src");
    preview.style.display = "none";
    emptyState.style.display = "grid";
    return;
  }

  preview.src = URL.createObjectURL(selectedFile);
  preview.style.display = "block";
  emptyState.style.display = "none";
});

preview.addEventListener("load", drawRegions);
window.addEventListener("resize", drawRegions);

button.addEventListener("click", async () => {
  if (!selectedFile) {
    showError("Choose an image first.");
    return;
  }

  const formData = new FormData();
  formData.append("image", selectedFile);

  button.disabled = true;
  statusText.textContent = "Analyzing...";
  statusText.classList.remove("error");

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "Analysis failed.");
    }

    renderResult(payload);
    statusText.textContent = `Analyzed ${payload.width} x ${payload.height}px image.`;
  } catch (error) {
    showError(error.message);
  } finally {
    button.disabled = false;
  }
});

function renderResult(payload) {
  summary.textContent = payload.summary;
  brightness.textContent = payload.metrics.brightness;
  contrast.textContent = payload.metrics.contrast;
  edges.textContent = `${payload.metrics.edge_density}%`;

  colors.innerHTML = payload.dominant_colors
    .map(
      (color) => `
        <div class="color">
          <span class="swatch" style="background:${color.hex}"></span>
          <span><strong>${color.hex}</strong><br>${color.percent}%</span>
        </div>
      `,
    )
    .join("");

  latestRegions = payload.regions;
  latestImageSize = { width: payload.width, height: payload.height };
  regions.innerHTML = latestRegions.length
    ? latestRegions
        .map(
          (region, index) => `
            <div class="region">
              <strong>Region ${index + 1}</strong>
              ${region.width} x ${region.height}px, area ${region.area}
            </div>
          `,
        )
        .join("")
    : '<div class="region"><strong>No strong regions</strong>Try an image with clearer edges.</div>';

  drawRegions();
}

function drawRegions() {
  const context = overlay.getContext("2d");
  const imageRect = preview.getBoundingClientRect();
  const parentRect = preview.parentElement.getBoundingClientRect();

  overlay.width = imageRect.width;
  overlay.height = imageRect.height;
  overlay.style.left = `${imageRect.left - parentRect.left}px`;
  overlay.style.top = `${imageRect.top - parentRect.top}px`;

  context.clearRect(0, 0, overlay.width, overlay.height);
  if (!latestImageSize || !latestRegions.length) {
    return;
  }

  const scaleX = overlay.width / latestImageSize.width;
  const scaleY = overlay.height / latestImageSize.height;

  context.strokeStyle = "#14b8a6";
  context.lineWidth = 2;
  context.font = "13px system-ui";
  context.fillStyle = "#14b8a6";

  latestRegions.forEach((region, index) => {
    const x = region.x * scaleX;
    const y = region.y * scaleY;
    const width = region.width * scaleX;
    const height = region.height * scaleY;
    context.strokeRect(x, y, width, height);
    context.fillText(`${index + 1}`, x + 5, y + 16);
  });
}

function showError(message) {
  statusText.textContent = message;
  statusText.classList.add("error");
}
