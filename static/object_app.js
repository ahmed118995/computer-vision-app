const objectInput = document.querySelector("#objectInput");
const detectButton = document.querySelector("#detectButton");
const objectStatus = document.querySelector("#objectStatus");
const objectPreview = document.querySelector("#objectPreview");
const objectOverlay = document.querySelector("#objectOverlay");
const objectEmptyState = document.querySelector("#objectEmptyState");
const objectCount = document.querySelector("#objectCount");
const objectSize = document.querySelector("#objectSize");
const detectionList = document.querySelector("#detectionList");

let objectFile = null;
let detections = [];
let analyzedSize = null;

objectInput.addEventListener("change", () => {
  objectFile = objectInput.files[0] || null;
  detections = [];
  analyzedSize = null;
  objectStatus.textContent = "";
  objectStatus.classList.remove("error");
  objectCount.textContent = "0";
  objectSize.textContent = "--";
  detectionList.innerHTML = "";
  drawDetections();

  if (!objectFile) {
    objectPreview.removeAttribute("src");
    objectPreview.style.display = "none";
    objectEmptyState.style.display = "grid";
    return;
  }

  objectPreview.src = URL.createObjectURL(objectFile);
  objectPreview.style.display = "block";
  objectEmptyState.style.display = "none";
});

objectPreview.addEventListener("load", drawDetections);
window.addEventListener("resize", drawDetections);

detectButton.addEventListener("click", async () => {
  if (!objectFile) {
    showObjectError("Choose an image first.");
    return;
  }

  const formData = new FormData();
  formData.append("image", objectFile);

  detectButton.disabled = true;
  objectStatus.textContent = "Detecting...";
  objectStatus.classList.remove("error");

  try {
    const response = await fetch("/api/detect", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "Detection failed.");
    }

    renderDetections(payload);
    objectStatus.textContent = `Processed ${payload.width} x ${payload.height}px image.`;
  } catch (error) {
    showObjectError(error.message);
  } finally {
    detectButton.disabled = false;
  }
});

function renderDetections(payload) {
  detections = payload.detections;
  analyzedSize = { width: payload.width, height: payload.height };
  objectCount.textContent = payload.count;
  objectSize.textContent = `${payload.width} x ${payload.height}`;

  detectionList.innerHTML = detections.length
    ? detections
        .map(
          (item, index) => `
            <div class="detection">
              <span class="badge">${index + 1}</span>
              <div>
                <strong>${item.label}</strong>
                <span>${Math.round(item.confidence * 100)}% confidence, ${item.width} x ${item.height}px</span>
              </div>
            </div>
          `,
        )
        .join("")
    : '<div class="detection empty"><strong>No objects found</strong><span>Try a clearer image with stronger object/background separation.</span></div>';

  drawDetections();
}

function drawDetections() {
  const context = objectOverlay.getContext("2d");
  const imageRect = objectPreview.getBoundingClientRect();
  const parentRect = objectPreview.parentElement.getBoundingClientRect();

  objectOverlay.width = imageRect.width;
  objectOverlay.height = imageRect.height;
  objectOverlay.style.left = `${imageRect.left - parentRect.left}px`;
  objectOverlay.style.top = `${imageRect.top - parentRect.top}px`;

  context.clearRect(0, 0, objectOverlay.width, objectOverlay.height);
  if (!analyzedSize || !detections.length) {
    return;
  }

  const scaleX = objectOverlay.width / analyzedSize.width;
  const scaleY = objectOverlay.height / analyzedSize.height;

  context.lineWidth = 3;
  context.font = "bold 13px system-ui";

  detections.forEach((item, index) => {
    const x = item.x * scaleX;
    const y = item.y * scaleY;
    const width = item.width * scaleX;
    const height = item.height * scaleY;
    const label = `${index + 1} ${item.label}`;
    const labelWidth = context.measureText(label).width + 12;

    context.strokeStyle = "#22c55e";
    context.fillStyle = "rgba(34, 197, 94, 0.18)";
    context.strokeRect(x, y, width, height);
    context.fillRect(x, y, width, height);

    context.fillStyle = "#16a34a";
    context.fillRect(x, Math.max(0, y - 24), labelWidth, 22);
    context.fillStyle = "#ffffff";
    context.fillText(label, x + 6, Math.max(15, y - 8));
  });
}

function showObjectError(message) {
  objectStatus.textContent = message;
  objectStatus.classList.add("error");
}
