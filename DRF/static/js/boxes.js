// ==============================
// 검출 박스 그리기 (F-10)
// - ① 이미지 칸 위에 빨간 테두리 <div> 를 겹쳐서 그림
// - 좌표는 원본 사진 기준 → 화면에 맞게 비율 · 여백 계산
// - 위치를 % 로 지정해서 창 크기가 바뀌어도 그대로 맞음
// (inference.js, history.js 에서 같이 사용)
// ==============================

// boxes : [{ label, confidence, bbox: [x1, y1, x2, y2] }]
function drawBoxes(boxes) {
    clearBoxes();

    const imageBox = document.getElementById("imageBox");
    const image = document.getElementById("imagePreview");

    const boxW = imageBox.clientWidth;
    const boxH = imageBox.clientHeight;
    const imgW = image.naturalWidth;
    const imgH = image.naturalHeight;

    // 사진이 아직 안 불러와졌으면 그리지 않음
    if (!imgW || !imgH) return;

    // object-fit: contain → 사진 전체가 칸 안에 들어가는 비율
    const scale = Math.min(boxW / imgW, boxH / imgH);

    // 남는 공간(회색 여백)의 절반만큼 밀기 → 사진이 가운데 있으므로
    const offsetX = (boxW - imgW * scale) / 2;
    const offsetY = (boxH - imgH * scale) / 2;

    for (const b of boxes) {
        const [x1, y1, x2, y2] = b.bbox;

        const el = document.createElement("div");
        el.className = "bbox";
        el.style.left = `${((offsetX + x1 * scale) / boxW) * 100}%`;
        el.style.top = `${((offsetY + y1 * scale) / boxH) * 100}%`;
        el.style.width = `${(((x2 - x1) * scale) / boxW) * 100}%`;
        el.style.height = `${(((y2 - y1) * scale) / boxH) * 100}%`;

        const label = document.createElement("span");
        label.textContent = `${b.label} ${toPercent(b.confidence)}`;
        el.appendChild(label);
        imageBox.appendChild(el);

        // 이름표가 사진 칸 밖으로 잘리면 안쪽으로 옮김
        // - 오른쪽 끝 : 박스 오른쪽에 맞춤 / 위쪽 끝 : 박스 아래에 붙임
        if (el.offsetLeft + label.offsetWidth > boxW) {
            label.style.left = "auto";
            label.style.right = "-2px";
        }
        if (el.offsetTop < label.offsetHeight) {
            label.style.bottom = "auto";
            label.style.top = "100%";
        }
    }
}

// 그려둔 박스 모두 지우기
function clearBoxes() {
    document.querySelectorAll("#imageBox .bbox").forEach((el) => el.remove());
}