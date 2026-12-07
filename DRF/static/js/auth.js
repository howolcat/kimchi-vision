// ==============================
// 로그인이 필요한 화면 공통 (추론 화면 · 관리자 통계 화면)
// - 토큰이 없거나 만료 · 위조(401)면 로그인 화면으로 이동
// - 로그인 확인되면 이름 표시 + inference.js · history.js · dashboard.js 에 알림(auth:changed)
// - 관리자(is_staff)면 추론 화면에 '관리자 통계' 링크 표시
// - 로그아웃 : 토큰 지우고 로그인 화면으로
// ※ 화면 이동은 JS 가 하고, 실제 데이터 보호는 서버 API 권한(IsAuthenticated)이 함
// ==============================
document.addEventListener("DOMContentLoaded", async function () {
    // 로그인 화면으로 (replace : 뒤로 가기로 이 화면에 돌아오지 않게)
    function goLogin() {
        clearTokens();
        location.replace("/accounts/login/");
    }

    document.getElementById("logoutBtn").addEventListener("click", goLogin);

    if (!localStorage.getItem("access_token")) {
        goLogin();
        return;
    }

    // GET /accounts/api/me/ ← api.js 가 Access Token 을 헤더에 붙여서 보냄
    try {
        const response = await api.get("/accounts/api/me/");

        document.getElementById("userName").textContent = response.data.username;
        document.getElementById("userBox").style.display = "block";

        // 관리자 통계 링크 : 추론 화면에만 있음 (통계 화면에는 없어서 null)
        const dashboardLink = document.getElementById("dashboardLink");
        if (dashboardLink && response.data.is_staff) {
            dashboardLink.style.display = "inline";
        }

        notifyAuthChanged(true, response.data.username);
    } catch (error) {
        console.error("로그인 확인 실패:", error.response?.data || error);
        goLogin();
    }
});