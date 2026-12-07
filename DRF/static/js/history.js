// ==============================
// 내 검사 이력 (F-09)
// - 로그인하면 목록을 불러옴
// - 한 줄을 누르면 상세(판정 · 이물 목록)를 아래에 표시
// - AI 추론이 끝나면(inference:done) 목록 새로고침
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const historyBox = document.getElementById("historyBox");
    const historyDetail = document.getElementById("historyDetail");
    // ① 사진 칸 (inference.js 와 같은 칸을 씀)
    const imageInput = document.getElementById("imageInput");
    const imagePreview = document.getElementById("imagePreview");

    // ------------------------------
    // 목록 불러오기
    // GET /inspections/api/attempts/
    // ------------------------------
    async function loadHistory() {
        historyDetail.innerHTML = "";

        try {
            const response = await api.get("/inspections/api/attempts/");
            renderList(response.data);
        } catch (error) {
            historyBox.innerHTML = `<p class="error-text">이력을 불러오지 못했습니다: ${getErrorMessage(error)}</p>`;
        }
    }

    // ------------------------------
    // 목록 표시
    // - data-id : 줄을 눌렀을 때 어떤 기록인지 알기 위한 번호
    // ------------------------------
    function renderList(attempts) {
        if (attempts.length === 0) {
            historyBox.innerHTML = `<p class="muted">아직 검사 기록이 없습니다.</p>`;
            return;
        }

        const rows = attempts
            .map((a) => `
                <tr data-id="${a.id}">
                    <td>${new Date(a.requested_at).toLocaleString("ko-KR")}</td>
                    <td>${escapeHtml(a.file_name)}</td>
                    <td>${a.status === "SUCCESS" ? "성공" : "실패"}</td>
                    <td>${a.decision ?? "-"}</td>
                    <td>${a.box_count ?? "-"}</td>
                </tr>`)
            .join("");

        historyBox.innerHTML = `
            <table class="history-table">
                <thead>
                    <tr><th>요청 시각</th><th>파일명</th><th>상태</th><th>판정</th><th>박스</th></tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        `;
    }

    // ------------------------------
    // 상세 표시
    // - 실패한 검사는 result 가 null
    // ------------------------------
    function renderDetail(attempt) {
        const result = attempt.result;

        if (!result) {
            historyDetail.innerHTML = `<p class="error-text">${escapeHtml(attempt.file_name)} : 추론에 실패한 검사입니다.</p>`;
            return;
        }

        const boxItems = result.boxes
            .map((b) => `<li>${b.label} (${toPercent(b.confidence)})</li>`)
            .join("");

        historyDetail.innerHTML = `
            <p><strong>${escapeHtml(attempt.file_name)}</strong> · 판정 ${result.decision}</p>
            <p>최고 확신도 ${result.confidence === null ? "-" : toPercent(result.confidence)} · 추론 ${result.inference_ms} ms</p>
            ${boxItems ? `<ul class="detection-list">${boxItems}</ul>` : ""}
        `;
    }

    // ------------------------------
    // ① 사진 칸에 그때 사진 + 박스 (F-10)
    // - 올려둔 사진 선택은 해제 → "보이는 사진 = 추론할 사진" 을 항상 맞춤
    // GET /inspections/api/attempts/<id>/image/
    // ------------------------------
        async function showImage(attempt) {
        // 파일 선택 해제 → inference.js 의 change 처리(미리보기 · 박스 · 추론 버튼 초기화)를 그대로 사용
        imageInput.value = "";
        imageInput.dispatchEvent(new Event("change"));

        document.getElementById("resultBox").innerHTML = `<p class="muted">과거 검사를 보는 중입니다. 새로 검사하려면 파일을 불러와 주세요.</p>`;
        document.getElementById("fileName").textContent = `이력: ${attempt.file_name}`;

        // 사진 API 는 JWT 가 필요 → <img src="주소"> 는 헤더에 토큰을 못 실어서
        // axios(api.js 가 토큰 첨부)로 파일을 받은 뒤, 브라우저 안의 임시 주소로 바꿔서 표시
        let response;
        try {
            response = await api.get(`/inspections/api/attempts/${attempt.id}/image/`, { responseType: "blob" });
        } catch (error) {
            console.error("사진 불러오기 실패:", error.response?.status || error);
            return;
        }
        const imageUrl = URL.createObjectURL(response.data);

        // 사진을 다 불러온 뒤에 박스를 그림 (naturalWidth 가 있어야 계산 가능)
        imagePreview.addEventListener("load", function () {
            URL.revokeObjectURL(imageUrl);   // 화면에 그렸으면 임시 주소는 메모리에서 해제

            // 그사이 다른 사진을 불러왔으면 그리지 않음
            if (imagePreview.src !== imageUrl) return;

            imagePreview.style.display = "block";
            document.getElementById("imagePlaceholder").style.display = "none";

            // 이력 박스(x1 ~ y2) → drawBoxes 가 받는 모양(bbox)으로 바꿔서 전달
            const boxes = attempt.result
                ? attempt.result.boxes.map((b) => ({ ...b, bbox: [b.x1, b.y1, b.x2, b.y2] }))
                : [];
            drawBoxes(boxes);
        }, { once: true });

        imagePreview.src = imageUrl;
    }
    // ------------------------------
    // 줄 클릭 → 상세 불러오기
    // GET /inspections/api/attempts/<id>/
    // (표는 새로 그려지므로 historyBox 한 곳에서 클릭을 받음)
    // ------------------------------
    historyBox.addEventListener("click", async function (e) {
        const row = e.target.closest("tr[data-id]");
        if (!row) return;

        historyBox.dataset.selectedId = row.dataset.id;  // 마지막으로 누른 줄 번호

        try {
            const response = await api.get(`/inspections/api/attempts/${row.dataset.id}/`);

            // 그사이 다른 줄을 눌렀으면 이 응답은 버림 (늦게 온 응답이 화면을 덮어쓰지 않게)
            if (historyBox.dataset.selectedId !== row.dataset.id) return;

            renderDetail(response.data);
            showImage(response.data);
        } catch (error) {
            historyDetail.innerHTML = `<p class="error-text">상세를 불러오지 못했습니다: ${getErrorMessage(error)}</p>`;
        }
    });

    // ------------------------------
    // 로그인 상태가 바뀌면 (auth.js → api.js 의 notifyAuthChanged)
    // ------------------------------
    document.addEventListener("auth:changed", function (e) {
        if (e.detail.isAuthenticated) {
            loadHistory();
        } else {
            historyBox.innerHTML = `<p class="muted">로그인 후 검사 이력을 볼 수 있습니다.</p>`;
            historyDetail.innerHTML = "";
        }
    });

    // AI 추론이 끝나면 (inference.js) 목록 새로고침
    document.addEventListener("inference:done", loadHistory);
});