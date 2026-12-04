// ==============================
// 내 검사 이력 (F-09)
// - 로그인하면 목록을 불러옴
// - 한 줄을 누르면 상세(판정 · 이물 목록)를 아래에 표시
// - AI 추론이 끝나면(inference:done) 목록 새로고침
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const historyBox = document.getElementById("historyBox");
    const historyDetail = document.getElementById("historyDetail");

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
                    <td>${a.file_name}</td>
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
            historyDetail.innerHTML = `<p class="error-text">${attempt.file_name} : 추론에 실패한 검사입니다.</p>`;
            return;
        }

        const boxItems = result.boxes
            .map((b) => `<li>${b.label} (${toPercent(b.confidence)})</li>`)
            .join("");

        historyDetail.innerHTML = `
            <p><strong>${attempt.file_name}</strong> · 판정 ${result.decision}</p>
            <p>최고 확신도 ${result.confidence === null ? "-" : toPercent(result.confidence)} · 추론 ${result.inference_ms} ms</p>
            ${boxItems ? `<ul class="detection-list">${boxItems}</ul>` : ""}
        `;
    }

    // ------------------------------
    // 줄 클릭 → 상세 불러오기
    // GET /inspections/api/attempts/<id>/
    // (표는 새로 그려지므로 historyBox 한 곳에서 클릭을 받음)
    // ------------------------------
    historyBox.addEventListener("click", async function (e) {
        const row = e.target.closest("tr[data-id]");
        if (!row) return;

        try {
            const response = await api.get(`/inspections/api/attempts/${row.dataset.id}/`);
            renderDetail(response.data);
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