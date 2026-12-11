// ==============================
// 관리자 통계 (F-3-13 ~ F-3-15)
// GET /dash/api/stats/ → 요약 · 일별 · 이물 종류별 표
// auth.js 가 로그인 확인을 끝낸 뒤(auth:changed) 불러옴
// ==============================
document.addEventListener("auth:changed", async function dash_load_stats() {
    const summaryBox = document.getElementById("summaryBox");

    // 값이 null 이면 N/A (분모가 0 이라 계산 불가)
    // 소수점 : 비율 둘째 자리, 시간 첫째 자리 (03-4 KPI정의) → 50 도 "50.00" 으로 표시
    function dash_format_value(value, digits, unit) {
        return value === null ? "N/A" : `${value.toFixed(digits)}${unit}`;
    }

    // 표 만들기 : headers = 머리글 목록, rows = 줄마다 [칸, 칸, ...]
    function dash_build_table(headers, rows) {
        if (rows.length === 0) {
            return `<p class="muted">아직 데이터가 없습니다.</p>`;
        }

        const head = headers.map((h) => `<th>${h}</th>`).join("");
        const body = rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");

        return `<table class="history-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
    }

    try {
        const { data } = await api.get("/dash/api/stats/");
        const s = data.summary;

        summaryBox.innerHTML = dash_build_table(
            ["전체 검사", "불량 판정률", "작업 실패율", "평균 추론 시간"],
            [[`${s.total}건`, dash_format_value(s.ng_rate, 2, "%"), dash_format_value(s.fail_rate, 2, "%"), dash_format_value(s.avg_inference_ms, 1, " ms")]]
        );

        document.getElementById("dailyBox").innerHTML = dash_build_table(
            ["날짜", "전체", "OK", "NG", "실패"],
            data.daily.map((d) => [d.day, d.total, d.ok, d.ng, d.failed])
        );

        document.getElementById("labelBox").innerHTML = dash_build_table(
            ["이물 종류", "검출 수"],
            data.labels.map((l) => [l.label, l.count])
        );
    } catch (error) {
                // 403 = 로그인은 했지만 관리자가 아님
        const message = error.response?.status === 403
            ? "관리자만 볼 수 있습니다."
            : `통계를 불러오지 못했습니다: ${com_get_error_message(error)}`;
        summaryBox.innerHTML = `<p class="error-text">${message}</p>`;
    }
});