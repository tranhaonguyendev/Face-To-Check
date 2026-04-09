const scanButton = document.getElementById("scan-button");
const messageBox = document.getElementById("message");
const attendanceBody = document.getElementById("attendance-body");
const attendanceCount = document.getElementById("attendance-count");
const camera = document.getElementById("camera");
const cameraPlaceholder = document.getElementById("camera-placeholder");
const snapshotCanvas = document.createElement("canvas");
let mediaStream = null;

function setMessage(kind, text) {
  messageBox.className = `message ${kind}`;
  messageBox.textContent = text;
}

function setIdleMessage(text) {
  messageBox.className = "message idle";
  messageBox.textContent = text;
}

function renderRows(records) {
  attendanceCount.textContent = `${records.length} người`;
  if (!records.length) {
    attendanceBody.innerHTML = '<tr><td class="empty" colspan="4">Chưa có ai báo danh.</td></tr>';
    return;
  }

  attendanceBody.innerHTML = records.map((item) => `
    <tr>
      <td data-label="Họ tên">${item.name}</td>
      <td data-label="Số báo danh">${item.student_id}</td>
      <td data-label="Ngày">${item.attendance_date}</td>
      <td data-label="Thời gian">${item.checked_in_at}</td>
    </tr>
  `).join("");
}

async function refreshDashboard() {
  const response = await fetch("/api/dashboard");
  const data = await response.json();
  renderRows(data.attendance);
}

async function ensureCamera() {
  if (mediaStream) {
    return true;
  }

  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 860 } },
      audio: false,
    });
    camera.srcObject = mediaStream;
    cameraPlaceholder.classList.add("hidden");
    setIdleMessage("Camera đã sẵn sàng.");
    return true;
  } catch (error) {
    setMessage("error", "Không mở được camera trên trình duyệt.");
    return false;
  }
}

function captureCurrentFrame() {
  if (!mediaStream || !camera.videoWidth || !camera.videoHeight) {
    return null;
  }

  snapshotCanvas.width = camera.videoWidth;
  snapshotCanvas.height = camera.videoHeight;
  const context = snapshotCanvas.getContext("2d");
  context.save();
  context.translate(snapshotCanvas.width, 0);
  context.scale(-1, 1);
  context.drawImage(camera, 0, 0, snapshotCanvas.width, snapshotCanvas.height);
  context.restore();
  return snapshotCanvas.toDataURL("image/jpeg", 0.92);
}

scanButton.addEventListener("click", async () => {
  const ready = await ensureCamera();
  if (!ready) {
    return;
  }

  const image = captureCurrentFrame();
  if (!image) {
    setMessage("error", "Chưa lấy được hình từ camera.");
    return;
  }

  scanButton.disabled = true;
  setMessage("idle", "Đang xử lý khuôn mặt...");
  try {
    const response = await fetch("/api/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image }),
    });
    const data = await response.json();
    setMessage(data.success ? "success" : "error", data.message);
    await refreshDashboard();
  } catch (error) {
    setMessage("error", "Không thể gọi chức năng báo danh.");
  } finally {
    scanButton.disabled = false;
  }
});

refreshDashboard();
ensureCamera();
setInterval(refreshDashboard, 5000);
